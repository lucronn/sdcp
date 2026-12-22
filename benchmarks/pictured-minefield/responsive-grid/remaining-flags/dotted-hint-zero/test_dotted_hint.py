import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image

import minefield


# Neutral ink of the visible ? = 0 label on the original 459-pixel frame.
LABEL = bytes.fromhex(
    "3e00000000000001e0ff0000000000000ff3cf0000000000001cf00e00000000000070e00c000000000000c0e0"
    "3800000000000381c0e00000000000070383c00003ffe0000e6707000007ffc0001ce61c00000000000039cc3000"
    "00000000007038e0000000000000e071c000007ffc0001c0e0000000fff8000181c000000000000003870e00000"
    "0000000038e1c00000000000007f83800000000000003e0")


class DottedHintTests(unittest.TestCase):
    def setUp(self):
        pixels = np.unpackbits(np.frombuffer(LABEL, dtype=np.uint8), count=18*71)
        self.ink = pixels.reshape(18, 71).astype(bool)
        self.grid = minefield.Grid((0,46,92,138,184,230), (0,46,92))

    def observe(self, mask, reader=lambda crop, side: None, twice=False):
        gray = np.full((180, 250), 224, dtype=np.uint8)
        gray[105:123, 29:100][mask] = 18
        if twice:
            gray[105:123, 141:212][mask] = 18
        picture = Image.fromarray(gray).convert("RGB")
        return minefield.help_control(picture, gray.astype(np.int16), self.grid, reader)

    def test_actual_dotted_zero_is_read_when_general_tile_digit_is_unknown(self):
        self.assertEqual(self.observe(self.ink)[0], 0)
        self.assertEqual(self.observe(self.ink, lambda crop, side: 3)[0], 3)

    def test_help_label_must_be_whole_and_unique(self):
        without_question = self.ink.copy()
        without_question[:, :10] = False
        self.assertIsNone(self.observe(without_question))
        self.assertIsNone(self.observe(self.ink, twice=True))

    def test_center_mark_needs_a_closed_and_recognized_zero(self):
        open_top = self.ink.copy()
        open_top[:5, 64:67] = False
        self.assertIsNone(self.observe(open_top))
        for reading in (None, 6, 8):
            with self.subTest(reading=reading), patch.object(minefield, "printed_digit", return_value=reading):
                self.assertIsNone(self.observe(self.ink))
