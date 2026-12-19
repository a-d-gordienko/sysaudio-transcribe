"""Тесты сегментации: тишина, речь с паузой, принудительный разрез."""

import unittest

import numpy as np

from audio_capture import SAMPLE_RATE, Segmenter

BLOCK = int(SAMPLE_RATE * 0.25)
SILENCE_RMS = 0.01
MAX_CHUNK_SEC = 8.0


def speech_blocks(count, amplitude=0.2):
    return [np.full(BLOCK, amplitude, dtype=np.float32) for _ in range(count)]


def silence_blocks(count):
    return [np.zeros(BLOCK, dtype=np.float32) for _ in range(count)]


class SegmenterTest(unittest.TestCase):
    def setUp(self):
        self.segmenter = Segmenter(SILENCE_RMS, MAX_CHUNK_SEC)

    def feed(self, blocks):
        segments = []
        for block in blocks:
            segments.extend(self.segmenter.feed(block))
        return segments

    def test_silence_gives_no_segments(self):
        # 10 с тишины — дольше max_chunk_sec, но распознавать нечего
        segments = self.feed(silence_blocks(int(10 / 0.25)))
        self.assertEqual(segments, [])

    def test_speech_then_pause_gives_one_segment(self):
        segments = self.feed(speech_blocks(8) + silence_blocks(8))
        self.assertEqual(len(segments), 1)
        # 2 с речи + хвост тишины до срабатывания паузы
        self.assertGreaterEqual(segments[0].size, 2 * SAMPLE_RATE)
        self.assertLess(segments[0].size, 3 * SAMPLE_RATE)

    def test_long_speech_cut_by_max_chunk_sec(self):
        # 20 с непрерывной речи без пауз -> режем принудительно по 8 с
        segments = self.feed(speech_blocks(80))
        self.assertEqual(len(segments), 2)
        self.assertEqual(segments[0].size, int(MAX_CHUNK_SEC * SAMPLE_RATE))
        self.assertEqual(segments[1].size, int(MAX_CHUNK_SEC * SAMPLE_RATE))

    def test_pause_does_not_split_next_phrase(self):
        segments = self.feed(speech_blocks(4) + silence_blocks(8) + speech_blocks(4) + silence_blocks(8))
        self.assertEqual(len(segments), 2)


if __name__ == "__main__":
    unittest.main()
