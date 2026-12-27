"""Check the exact maze evidence used when a pickup message covers a passage."""
import ctypes
from io import BytesIO
import random
import unittest
from unittest.mock import patch

from PIL import Image

import agent
import jpeg_rows


class TerrainWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        stream = BytesIO()
        # High frequency color changes expose rounding and chroma-edge errors.
        rgb = random.Random(9031).randbytes(1600 * 1000 * 3)
        Image.frombytes("RGB", (1600, 1000), rgb).save(stream, "JPEG", quality=79, subsampling=2)
        cls.jpeg = stream.getvalue()
        with Image.open(stream) as original:
            cls.board = original.resize((720, 480), Image.Resampling.BILINEAR, box=jpeg_rows.MazeBoardFilter.box)

    def test_all_widths_against_full_board(self):
        self.assertIsNotNone(jpeg_rows.read_frame(self.jpeg, 1600, 1000, 2))
        for count in range(1, 6):
            for col, row in [(0, 0), (30 - count, 19), (7, 8), (1, 18)]:
                box = (24*col, 24*row, 24*(col + count), 24*(row + 1))
                with self.subTest(box=box):
                    strip = jpeg_rows._maze_strip(self.jpeg, box)
                    self.assertEqual(strip.size, (24 * count, 24))
                    self.assertEqual(strip.tobytes(), self.board.crop(box).tobytes())
                    if count == 1:
                        self.assertEqual(strip.tobytes(), jpeg_rows._maze_tile(self.jpeg, 30*row + col))

    def test_unaligned_or_ineligible_requests(self):
        for box in [None, (), (0, 0, 24), (0, 0, 24.0, 24), (False, 0, 24, 24),
                    (-24, 0, 24, 24), (696, 0, 744, 24), (24, 0, 24, 24),
                    (0, 0, 144, 24), (0, 480, 24, 504), (0, 0, 24, 48), (1, 2, 25, 26)]:
            with self.subTest(box=box):
                self.assertIsNone(jpeg_rows._maze_strip(self.jpeg, box))
        self.assertIsNone(jpeg_rows._maze_strip(self.jpeg[:-2], (0, 0, 24, 24)))

    def test_native_bounds_before_writing(self):
        read = jpeg_rows._decoder().maze_strip
        pixels = ctypes.create_string_buffer(6 * 24 * 24 * 3)
        for index, width, length in [(29, 2, 3456), (600, 1, 1728), (0, 0, 0),
                                     (0, 6, 10368), (4, 5, 8639)]:
            self.assertEqual(read(self.jpeg, len(self.jpeg), index, width, pixels, length), 0)
        self.assertFalse(any(pixels.raw))

    def test_old_helper_and_declined_decode_use_general_reader(self):
        box = (48, 96, 168, 120)
        for reader in (None, lambda *_: 0):
            with patch.object(jpeg_rows._decoder(), "maze_strip", reader):
                picture = agent.NativeMazePatch(self.jpeg)
                self.assertEqual(picture.crop(box).tobytes(), self.board.crop(box).tobytes())
                self.assertIsNotNone(picture.board)
        with patch.object(jpeg_rows, "_decoder", return_value=None):
            self.assertEqual(agent.NativeMazePatch(self.jpeg).crop(box).tobytes(), self.board.crop(box).tobytes())

    def test_repeat_and_second_suspect(self):
        box = (0, 240, 72, 264)
        other = (600, 240, 720, 264)
        picture = agent.NativeMazePatch(self.jpeg)
        with patch.object(jpeg_rows, "_maze_strip", wraps=jpeg_rows._maze_strip) as strip:
            first = picture.crop(box)
            first.paste("black", (0, 0, *first.size))
            self.assertEqual(picture.crop(list(box)).tobytes(), self.board.crop(box).tobytes())
            self.assertIsNone(picture.board)
            for area in (other, box):
                self.assertEqual(picture.crop(area).tobytes(), self.board.crop(area).tobytes())
            self.assertIsNotNone(picture.board)
            strip.assert_called_once()
