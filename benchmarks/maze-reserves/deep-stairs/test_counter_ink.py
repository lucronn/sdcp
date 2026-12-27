"""Exercise counter extraction with and without the optional C reader."""

import unittest
from unittest.mock import patch

from PIL import Image

import agent
import mask_windows


def panel():
    text = 'XXXXXXXX16X50|XXXXXXXXXX2|XXXXXX2|XXXXXX4|'
    image = Image.new('RGB', (len(text) * 10, 10))
    for i, c in enumerate(text):
        width = 1 if c == '|' else 8
        if c.isdigit():
            glyph = Image.frombytes('1', (8, 10), agent.DUNGEON_DIGITS[int(c)].to_bytes(10, 'big'))
        else:
            glyph = Image.new('1', (width, 10), 255)
        image.paste(glyph, (i * 10, 0))
    return image


class CounterInkTests(unittest.TestCase):
    def test_same_fields_with_shared_rgb_bytes_and_portable_reader(self):
        image = panel()
        expected = dict(battery=16, nutrients=2, floor=2, score=4)
        self.assertEqual(agent.dungeon_hud(image), expected)
        readings = agent.DungeonReadings()
        with patch('agent.counter_ink', wraps=mask_windows.counter_ink) as read:
            self.assertEqual(readings.read_hud(image), expected)
            self.assertEqual(readings.read_hud(image), expected)
            read.assert_called_once_with(image.tobytes(), *image.size)
            self.assertIs(read.call_args.args[0], readings.hud_pixels[1])
        with patch('mask_windows.native_counter_ink', return_value=None):
            self.assertEqual(agent.DungeonReadings().read_hud(image), expected)
        image.paste(0, (image.width - 10, 0, image.width, image.height))
        self.assertEqual(readings.read_hud(image), {})

    def test_unsupported_modes_and_dimensions_use_pillow(self):
        image = panel()
        wide = Image.new('RGB', (4097, 10))
        wide.paste(image)
        tall = Image.new('RGB', (image.width, 257))
        tall.paste(image)
        with patch('mask_windows.native_counter_ink', side_effect=AssertionError):
            for other in (image.convert('L'), image.convert('RGBA'), wide, tall):
                self.assertEqual(agent.DungeonReadings().read_hud(other), agent.dungeon_hud(image))
            self.assertIsNone(mask_windows.counter_ink(b'12', 1, 1))
            self.assertIsNone(mask_windows.counter_ink(b'', 0, 1))

    def test_threshold_and_tight_half_open_bounds(self):
        image = Image.new('RGB', (4, 2), (99, 99, 99))
        for xy in ((0, 1), (1, 0), (3, 1)):
            image.putpixel(xy, (100, 100, 100))
        glyphs = mask_windows.counter_ink(image.tobytes(), *image.size)
        if mask_windows.native_counter_ink() is None:
            self.assertIsNone(glyphs)
        else:
            self.assertEqual(list(glyphs.items()), [
                ((0, 0, 2, 2), bytes([0, 255, 255, 0])),
                ((3, 1, 4, 2), bytes([255])),
            ])
