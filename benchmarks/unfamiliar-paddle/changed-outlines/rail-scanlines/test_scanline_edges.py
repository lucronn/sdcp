import random
import unittest
from unittest.mock import patch

from PIL import Image, ImageDraw

import change_scan
import paddle


def reference(pixels, width, rows, threshold):
    runs = []
    for x in range(1, width - 1):
        differences = [pixels[y * width + x + 1] - pixels[y * width + x - 1] for y in range(rows)]
        sign = 1 if min(differences) >= threshold else -1 if max(differences) <= -threshold else 0
        if sign:
            if runs and runs[-1][1] == x - 1 and runs[-1][2] == sign:
                runs[-1] = (runs[-1][0], x, sign)
            else:
                runs.append((x, x, sign))
    return [((left + right) / 2, sign) for left, right, sign in runs]


class ScanlineEdgeTests(unittest.TestCase):
    def test_all_scanlines_must_meet_the_signed_threshold(self):
        self.assertIsNotNone(change_scan.scanline_edge_reader())
        for level in (44, 45, 46, 255):
            up = bytes([0, 0, level, level])
            down = up[::-1]
            for rows in ([up] * 5, [down] * 5, [up] * 4 + [down], [up] * 4 + [bytes(4)]):
                band = b"".join(rows)
                self.assertEqual(change_scan.scanline_edges(band, 4, 5, 45),
                                 reference(band, 4, 5, 45))
        self.assertEqual(change_scan.scanline_edges(bytes([0, 0, 45, 45]) * 5, 4, 5, 45),
                         [(1.5, 1)])

    def test_order_and_centers_include_the_last_eligible_column(self):
        gen = random.Random(95324)
        for width, rows in ((3, 1), (29, 5), (113, 16), (4096, 3)):
            row = gen.randbytes(width)
            for pixels in (row * rows, gen.randbytes(width * rows)):
                for threshold in (1, 45, 255):
                    self.assertEqual(change_scan.scanline_edges(pixels, width, rows, threshold),
                                     reference(pixels, width, rows, threshold))

    def test_missing_native_reader_falls_back_and_unsupported_inputs_are_declined(self):
        gray = Image.new('L', (132, 96))
        painter = ImageDraw.Draw(gray)
        for left in (18, 108):
            painter.rectangle((left, 0, left + 4, 90), fill=255)
        guard = paddle.Shape(64, 68, 20, 4)
        pair = paddle.rail_limits(gray, guard)
        self.assertIsNotNone(pair)
        with patch.object(change_scan, 'scanline_edge_reader', return_value=None):
            self.assertEqual(paddle.rail_limits(gray, guard), pair)
        for args in ((b'1234', 3, 1, 45), (b'123', 3, 1, 0), (b'', 3, 0, 45),
                     (b'123', True, 1, 45), (b'123', 3, 1, 256)):
            self.assertIsNone(change_scan.scanline_edges(*args))
