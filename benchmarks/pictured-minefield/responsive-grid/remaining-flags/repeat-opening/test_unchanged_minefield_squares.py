import unittest
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
from PIL import Image, ImageDraw

import minefield


class OpeningTests(unittest.TestCase):
    def setUp(self):
        self.grid = minefield.Grid(tuple(range(0, 101, 20)), tuple(range(0, 101, 20)))
        self.player = minefield.Minefield()

    def observation(self, frame, color=(125,125,125), size=(100,100), reported=None):
        data = BytesIO()
        Image.new("RGB", size, color).save(data, "JPEG")
        w, h = reported or size
        return SimpleNamespace(frame=frame, image=data.getvalue(), last_action=None,
                               info={"width": w, "height": h})

    def test_identical_later_opening_confirms_with_one_geometry_read(self):
        with patch.object(minefield, "opening_grid", return_value=self.grid) as geometry, \
             patch.object(minefield, "flag_balance", return_value=5) as balance:
            self.assertEqual(self.player.decide(self.observation(4), None), ("skip", {}))
            self.assertEqual(self.player.decide(self.observation(4), None), ("skip", {}))
            self.assertEqual(self.player.decide(self.observation(8), None),
                             ("click", {"x": 10, "y": 10}))
        self.assertEqual((geometry.call_count, balance.call_count), (1, 1))
        self.assertEqual(self.player.flag_total, 5)

    def test_changed_opening_remeasures_both_geometry_and_current_balance(self):
        with patch.object(minefield, "opening_grid", return_value=self.grid) as geometry, \
             patch.object(minefield, "flag_balance", side_effect=(5,6)) as balance:
            self.player.decide(self.observation(4), None)
            self.assertEqual(self.player.decide(self.observation(8, color=(90,90,90)), None)[0], "click")
        self.assertEqual((geometry.call_count, balance.call_count), (2, 2))
        self.assertIsNone(self.player.flag_total)

    def test_dimension_mismatch_cannot_use_an_old_confirmation(self):
        with patch.object(minefield, "opening_grid", return_value=self.grid) as geometry, \
             patch.object(minefield, "flag_balance", return_value=None):
            self.player.decide(self.observation(4), None)
            self.assertEqual(self.player.decide(self.observation(8, reported=(200,100)), None), ("skip", {}))
            self.assertEqual(self.player.decide(self.observation(12), None), ("skip", {}))
            self.assertEqual(self.player.decide(self.observation(16), None)[0], "click")
        self.assertEqual(geometry.call_count, 2)
        self.assertIsNone(self.player.flag_total)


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
