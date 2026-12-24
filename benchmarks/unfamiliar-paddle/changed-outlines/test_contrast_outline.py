import unittest
from unittest.mock import patch

from PIL import Image, ImageChops, ImageFilter

import change_scan
import paddle


def reference(gray, threshold):
    high = gray.filter(ImageFilter.MaxFilter(3))
    low = gray.filter(ImageFilter.MinFilter(3))
    return ImageChops.subtract(high, low).point([255 if v >= threshold else 0 for v in range(256)])


class ChangedOutlineTests(unittest.TestCase):
    def test_changes_reach_the_adjacent_tiles_and_leave_prior_images_intact(self):
        engine = change_scan.contrast_reader()
        self.assertIsNotNone(engine)
        reader = change_scan.ContrastOutline(engine)
        for size in ((1, 1), (1, 17), (33, 1), (91, 37), (37, 91)):
            for threshold in (0, 35, 255):
                gray = Image.new("L", size)
                initial = reader.read(gray, threshold)
                self.assertEqual(initial.tobytes(), reference(gray, threshold).tobytes())
                self.assertEqual(reader.updated, gray.width * gray.height)
                self.assertEqual(reader.read(gray.copy(), threshold).tobytes(), initial.tobytes())
                self.assertEqual(reader.updated, 0)
                for x, y in ((0, 0), (31, 7), (32, 8), (gray.width-1, gray.height-1)):
                    if x < gray.width and y < gray.height:
                        for level in (34, 35, 255, 0):
                            gray.putpixel((x, y), level)
                            actual = reader.read(gray, threshold)
                            self.assertEqual(actual.tobytes(), reference(gray, threshold).tobytes())
                self.assertEqual(initial.tobytes(), reference(Image.new("L", size), threshold).tobytes())

    def test_unavailable_native_code_uses_the_established_reader(self):
        with patch.object(change_scan, "contrast_reader", return_value=None):
            self.assertIsNone(paddle.PaddlePlayer(("bottom", ())).outline)
        gray = Image.new("L", (40, 20))
        gray.putpixel((20, 10), 35)
        self.assertEqual(paddle.court_outline(gray).tobytes(), reference(gray, 35).tobytes())

    def test_pixels_next_to_a_tile_boundary_are_checked_on_both_sides(self):
        reader = change_scan.ContrastOutline(change_scan.contrast_reader())
        gray = Image.new("L", (96, 32))
        reader.read(gray, 35)
        gray.putpixel((32, 8), 35)
        mask = reader.read(gray, 35)
        self.assertEqual(reader.updated, 4 * 32 * 8)
        self.assertEqual(mask.getbbox(), (31, 7, 34, 10))
