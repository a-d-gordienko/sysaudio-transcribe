"""Захват системного звука (WASAPI loopback) и нарезка на сегменты для распознавания."""

import numpy as np
import soundcard as sc

SAMPLE_RATE = 16000
CHANNELS = 1
BLOCK_SEC = 0.25
SILENCE_WINDOW_SEC = 0.4
DEFAULT_SILENCE_RMS = 0.01
DEFAULT_MAX_CHUNK_SEC = 8.0


def rms(block):
    """Среднеквадратичная громкость блока."""
    if block.size == 0:
        return 0.0
    return float(np.sqrt(np.mean(np.square(block, dtype=np.float64))))


class Segmenter:
    """Копит блоки звука и отдаёт готовые сегменты.

    Режем по паузе (тишина длиной SILENCE_WINDOW_SEC) — тогда слова не рвутся
    на границах, — либо принудительно на max_chunk_sec, если паузы нет.
    Буфер без речи отбрасывается, чтобы тишина не росла в памяти и не шла в модель.
    """

    def __init__(self, silence_rms=DEFAULT_SILENCE_RMS, max_chunk_sec=DEFAULT_MAX_CHUNK_SEC,
                 sample_rate=SAMPLE_RATE):
        self._silence_rms = silence_rms
        self._max_samples = int(max_chunk_sec * sample_rate)
        self._pause_samples = int(SILENCE_WINDOW_SEC * sample_rate)
        self._blocks = []
        self._samples = 0
        self._silence_samples = 0
        self._has_speech = False

    def feed(self, block):
        """Добавляет блок, возвращает список готовых сегментов (возможно пустой)."""
        self._blocks.append(block)
        self._samples += block.size
        if rms(block) >= self._silence_rms:
            self._has_speech = True
            self._silence_samples = 0
        else:
            self._silence_samples += block.size

        if self._silence_samples < self._pause_samples and self._samples < self._max_samples:
            return []
        return self._cut()

    def _cut(self):
        segment = np.concatenate(self._blocks) if len(self._blocks) > 1 else self._blocks[0]
        has_speech = self._has_speech
        self._blocks = []
        self._samples = 0
        self._silence_samples = 0
        self._has_speech = False
        return [segment] if has_speech else []


class LoopbackCapture:
    """Читает звук с loopback-устройства устройства вывода по умолчанию."""

    def __init__(self, sample_rate=SAMPLE_RATE, block_sec=BLOCK_SEC):
        self._sample_rate = sample_rate
        self._block_frames = int(sample_rate * block_sec)
        self._speaker = sc.default_speaker()

    @property
    def device_name(self):
        return self._speaker.name

    def blocks(self, stop_event):
        """Генератор блоков float32 моно, пока не выставлен stop_event."""
        microphone = sc.get_microphone(self._speaker.name, include_loopback=True)
        with microphone.recorder(samplerate=self._sample_rate, channels=CHANNELS) as recorder:
            while not stop_event.is_set():
                data = recorder.record(numframes=self._block_frames)
                yield np.asarray(data, dtype=np.float32).reshape(-1)
