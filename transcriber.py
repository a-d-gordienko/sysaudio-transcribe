"""Обёртка faster-whisper: локальное распознавание с откатом на CPU int8."""

import os
import time
from pathlib import Path

import ctranslate2
import numpy as np
from faster_whisper import WhisperModel

CPU_DEVICE = "cpu"
CPU_COMPUTE_TYPE = "int8"
WARMUP_SEC = 0.5
SAMPLE_RATE = 16000
NVIDIA_PACKAGE_DIR = Path(ctranslate2.__file__).resolve().parent.parent / "nvidia"
_DLL_HANDLES = []


def add_cuda_dll_dirs():
    """Подключает DLL из пакетов nvidia-*: ctranslate2 ищет cuBLAS/cuDNN только у себя."""
    for folder in sorted(NVIDIA_PACKAGE_DIR.glob("*/bin")):
        # ссылки держим: с удалением объекта каталог выпадает из поиска DLL
        _DLL_HANDLES.append(os.add_dll_directory(str(folder)))
        os.environ["PATH"] = f"{folder}{os.pathsep}{os.environ['PATH']}"


class Transcriber:
    def __init__(self, model, device, compute_type):
        self.model = model
        self.device = device
        self.compute_type = compute_type
        self._engine = None

    def load(self):
        """Загружает модель с пробным прогоном. Возвращает предупреждение, если уехали на CPU.

        Прогон обязателен: нехватка DLL cuBLAS/cuDNN всплывает не при создании модели,
        а на первом инференсе, и без него фолбэк не сработал бы.
        """
        requested = f"{self.device}/{self.compute_type}"
        add_cuda_dll_dirs()
        try:
            self._engine = self._create()
            self._warm_up()
            return ""
        except Exception as exc:
            self.device = CPU_DEVICE
            self.compute_type = CPU_COMPUTE_TYPE
            self._engine = self._create()
            self._warm_up()
            return f"{self.model}: {requested} не поднялись ({exc}) - работаю на CPU int8"

    def _create(self):
        return WhisperModel(self.model, device=self.device, compute_type=self.compute_type)

    def _warm_up(self):
        segments, _ = self._engine.transcribe(np.zeros(int(WARMUP_SEC * SAMPLE_RATE), dtype=np.float32),
                                              language=None, vad_filter=True)
        for _ in segments:
            pass

    def transcribe(self, source):
        """source: массив float32 16 кГц или путь к файлу. Возвращает текст."""
        started = time.perf_counter()
        segments, info = self._engine.transcribe(source, language=None, vad_filter=True)
        text = " ".join(segment.text.strip() for segment in segments).strip()
        elapsed = time.perf_counter() - started
        print(f"[transcribe] {info.duration:.1f}s audio -> {elapsed:.2f}s "
              f"({self.device}/{self.compute_type})", flush=True)
        return text
