import unittest

import numpy as np
from PIL import Image, ImageDraw

import minefield


class TileReadingTests(unittest.TestCase):
    def setUp(self):
        self.saved = minefield.TileReadings()
        self.calls = []

        def number(face, side):
            color = face.getpixel((face.width // 2, face.height // 2))
            self.calls.append((color, side))
            return {(255, 0, 0): 1, (0, 130, 0): 2}.get(color)
        self.number = number

    def picture(self, pitch=20):
        photo = Image.new("RGB", (2*pitch, 2*pitch), "white")
        draw = ImageDraw.Draw(photo)
        for top in (0, pitch):
            for left in (0, pitch):
                draw.rectangle((left, top, left+pitch-1, top+pitch-1), fill=(180,)*3, outline=(85,)*3)
                photo.putpixel((left+pitch//2, top+pitch//2), (255,0,0))
        return minefield.Grid((0,pitch,2*pitch), (0,pitch,2*pitch)), photo

    def read(self, grid, photo, reader=None):
        gray = np.asarray(photo.convert("L"), dtype=np.int16)
        return minefield.read_cells(grid, photo, gray, reader or self.number, self.saved)

    def test_only_changed_color_is_read_even_at_identical_brightness(self):
        grid, photo = self.picture()
        self.assertEqual(self.read(grid, photo), (1,1,1,1))
        old_gray = photo.convert("L").tobytes()
        photo.putpixel((30,10), (0,130,0))
        self.assertEqual(old_gray, photo.convert("L").tobytes())
        self.assertEqual(self.read(grid, photo), (1,2,1,1))
        self.assertEqual(len(self.calls), 5)
        self.assertEqual(self.read(grid, photo), (1,2,1,1))
        self.assertEqual(len(self.calls), 5)
        self.assertEqual(len(self.saved.entries), 4)

    def test_unread_digit_is_preserved_until_reader_or_pixels_change(self):
        grid, photo = self.picture()
        photo.putpixel((10,10), (170,170,170))
        self.assertEqual(self.read(grid, photo)[0], minefield.UNREAD)
        self.assertEqual(self.read(grid, photo)[0], minefield.UNREAD)
        self.assertEqual(len(self.calls), 4)
        self.assertEqual(self.read(grid, photo, lambda face, side: 7), (7,7,7,7))

    def test_bad_board_clears_readings_and_a_resized_grid_is_fully_read(self):
        grid, photo = self.picture()
        self.read(grid, photo)
        broken = photo.copy()
        ImageDraw.Draw(broken).rectangle((0,0,19,19), fill=(120,)*3)
        self.assertIsNone(self.read(grid, broken))
        self.assertFalse(self.saved.entries)
        self.assertEqual(self.read(grid, photo), (1,1,1,1))
        wide, wide_photo = self.picture(25)
        self.assertEqual(self.read(wide, wide_photo), (1,1,1,1))
        self.assertEqual(len(self.calls), 12)
        self.assertIsNot(minefield.Minefield().tile_readings, minefield.Minefield().tile_readings)
