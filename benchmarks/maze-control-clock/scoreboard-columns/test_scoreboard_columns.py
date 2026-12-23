"""Compare scoreboard ink bounds with the portable Pillow definition."""
import random
import re
import unittest
from unittest.mock import patch

from PIL import Image

import mask_windows


def reference_boxes(mask):
    boxes = []
    for match in re.finditer(rb'\x01+', bytes(mask.getprojection()[0])):
        left, right = match.span()
        _, top, _, bottom = mask.crop((left, 0, right, mask.height)).getbbox()
        boxes.append((left, top, right, bottom))
    return boxes


class TestScoreboardColumns(unittest.TestCase):
    def test_disconnected_marks_and_blank(self):
        mask = Image.new("L", (11, 6))
        self.assertEqual(mask_windows.column_boxes(mask), [])
        for x, y in ((0, 5), (1, 1), (4, 0), (4, 5), (9, 4), (10, 5)):
            mask.putpixel((x, y), 1)
        self.assertEqual(mask_windows.column_boxes(mask), [(0, 1, 2, 6), (4, 0, 5, 6), (9, 4, 11, 6)])

    def test_edge_shapes_and_random_masks(self):
        rng = random.Random(832)
        for w, h in ((1, 1), (2, 256), (4096, 1), (319, 17), (1600, 40)):
            pixels = bytes(rng.choice((0, 0, 0, 0, 3, 255)) if x % 5 else 0
                           for y in range(h) for x in range(w))
            mask = Image.frombytes("L", (w, h), pixels)
            self.assertEqual(mask_windows.column_boxes(mask), reference_boxes(mask))

    def test_unavailable_or_unsupported(self):
        self.assertIsNone(mask_windows.column_boxes(Image.new("RGB", (2, 2))))
        self.assertIsNone(mask_windows.column_boxes(Image.new("L", (4100, 1))))
        self.assertIsNone(mask_windows.column_boxes(Image.new("L", (4, 257))))
        with patch("mask_windows.native_column_boxes", return_value=None):
            self.assertIsNone(mask_windows.column_boxes(Image.new("L", (1600, 40))))


if __name__ == "__main__":
    unittest.main()
