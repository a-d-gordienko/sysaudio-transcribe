"""Окно приложения: слушает системный звук, распознаёт речь и дописывает текст."""

import argparse
import json
import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, scrolledtext

import audio_capture
import transcriber

CONFIG_PATH = Path(__file__).with_name("config.json")
UI_POLL_MS = 100
DEFAULTS = {
    "model": "small",
    "device": "cuda",
    "compute_type": "float16",
    "silence_rms": audio_capture.DEFAULT_SILENCE_RMS,
    "max_chunk_sec": audio_capture.DEFAULT_MAX_CHUNK_SEC,
}


def load_config():
    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    return {**DEFAULTS, **config}


class App:
    def __init__(self, root, config, wav_path=None):
        self._root = root
        self._config = config
        self._wav_path = wav_path
        self._events = queue.Queue()
        self._segments = queue.Queue()
        self._stop_event = threading.Event()
        self._running = False
        self._model_ready = False
        self._device = ""
        self._note = ""
        self._transcriber = transcriber.Transcriber(config["model"], config["device"], config["compute_type"])
        self._build_ui()
        self._root.after(UI_POLL_MS, self._poll)
        if wav_path:
            self._root.after(0, self._transcribe_file)

    def _build_ui(self):
        self._root.title("sysaudio-transcribe")
        self._root.geometry("900x600")

        status = tk.Label(self._root, anchor="w", padx=8, pady=4)
        status.pack(side="top", fill="x")
        self._status = status

        buttons = tk.Frame(self._root)
        buttons.pack(side="bottom", fill="x")
        self._start_button = tk.Button(buttons, text="Старт", command=self._start, padx=10)
        self._start_button.pack(side="left", padx=4, pady=6)
        self._stop_button = tk.Button(buttons, text="Стоп", command=self._stop, padx=10)
        self._stop_button.pack(side="left", padx=4, pady=6)
        for title, command in (
            ("Копировать всё", self._copy_all),
            ("Сохранить…", self._save),
            ("Очистить", self._clear),
        ):
            tk.Button(buttons, text=title, command=command, padx=10).pack(side="left", padx=4, pady=6)

        self._text = scrolledtext.ScrolledText(self._root, wrap="word", undo=True)
        self._text.pack(side="top", fill="both", expand=True, padx=8, pady=(0, 4))
        self._render_status()
        self._render_buttons()

    # ── состояние ────────────────────────────────────────────────────────────
    def _render_buttons(self):
        self._start_button.config(state=tk.DISABLED if self._running else tk.NORMAL)
        self._stop_button.config(state=tk.NORMAL if self._running else tk.DISABLED)

    def _render_status(self):
        model = f"модель: {self._config['model']}"
        engine = (f"{self._transcriber.device}/{self._transcriber.compute_type}"
                  if self._model_ready else "модель не загружена")
        parts = [model, engine, "слушаю" if self._running else "остановлено"]
        if self._device:
            parts.append(self._device)
        if self._note:
            parts.append(self._note)
        self._status.config(text=" | ".join(parts))

    def _poll(self):
        while True:
            try:
                kind, payload = self._events.get_nowait()
            except queue.Empty:
                break
            if kind == "text":
                self._append_text(payload)
            elif kind == "loaded":
                self._model_ready = True
                self._note = payload
                self._render_status()
            elif kind == "error":
                self._stop()
                self._note = payload
                self._render_status()
        self._root.after(UI_POLL_MS, self._poll)

    # ── запись ───────────────────────────────────────────────────────────────
    def _start(self):
        if self._running:
            return
        try:
            capture = audio_capture.LoopbackCapture()
        except Exception as exc:
            self._note = f"захват звука: {exc}"
            self._render_status()
            return
        # Свой event и очередь на каждый запуск: остановленный поток не должен
        # перехватывать сегменты следующего запуска.
        segments = queue.Queue()
        stop_event = threading.Event()
        self._segments = segments
        self._stop_event = stop_event
        self._note = ""
        self._device = capture.device_name
        self._running = True
        threading.Thread(target=self._capture_loop, args=(capture, segments, stop_event), daemon=True).start()
        threading.Thread(target=self._recognize_loop, args=(segments, stop_event), daemon=True).start()
        self._render_status()
        self._render_buttons()

    def _stop(self):
        if not self._running:
            return
        self._running = False
        self._stop_event.set()
        self._segments.put(None)
        self._render_status()
        self._render_buttons()

    def _capture_loop(self, capture, segments, stop_event):
        segmenter = audio_capture.Segmenter(self._config["silence_rms"], self._config["max_chunk_sec"])
        try:
            for block in capture.blocks(stop_event):
                for segment in segmenter.feed(block):
                    segments.put(segment)
        except Exception as exc:
            self._events.put(("error", f"захват звука: {exc}"))

    def _recognize_loop(self, segments, stop_event):
        try:
            self._events.put(("loaded", self._transcriber.load()))
        except Exception as exc:
            self._events.put(("error", f"модель не загрузилась: {exc}"))
            return
        while not stop_event.is_set():
            segment = segments.get()
            if segment is None or stop_event.is_set():
                return
            try:
                text = self._transcriber.transcribe(segment)
            except Exception as exc:
                self._events.put(("error", f"распознавание: {exc}"))
                return
            if text and not stop_event.is_set():
                self._events.put(("text", text))

    def _transcribe_file(self):
        self._note = f"файл: {self._wav_path.name}"
        self._render_status()
        threading.Thread(target=self._file_worker, daemon=True).start()

    def _file_worker(self):
        try:
            self._events.put(("loaded", self._transcriber.load()))
            text = self._transcriber.transcribe(str(self._wav_path))
        except Exception as exc:
            self._events.put(("error", f"файл не распознан: {exc}"))
            return
        if text:
            self._events.put(("text", text))
            print(text, flush=True)

    # ── кнопки ───────────────────────────────────────────────────────────────
    def _append_text(self, text):
        piece = text.strip()
        if not piece:
            return
        current = self._text.get("1.0", "end-1c")
        if current and not current[-1].isspace():
            piece = " " + piece
        self._text.insert("end", piece)
        self._text.see("end")

    def _copy_all(self):
        self._root.clipboard_clear()
        self._root.clipboard_append(self._text.get("1.0", "end-1c"))

    def _save(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Текстовые файлы", "*.txt")],
            initialfile="transcript.txt",
        )
        if not path:
            return
        Path(path).write_text(self._text.get("1.0", "end-1c"), encoding="utf-8")

    def _clear(self):
        self._text.delete("1.0", "end")


def main():
    parser = argparse.ArgumentParser(description="Распознавание речи из системного звука")
    parser.add_argument("--file", type=Path,
                        help="прогнать файл через тот же распознаватель, без захвата звука")
    args = parser.parse_args()

    root = tk.Tk()
    App(root, load_config(), args.file)
    root.mainloop()


if __name__ == "__main__":
    main()
