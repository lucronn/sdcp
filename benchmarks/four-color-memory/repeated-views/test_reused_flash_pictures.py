from io import BytesIO
import unittest
from unittest.mock import patch

from PIL import Image

import flash_sequence
from flash_sequence import FlashSequence, MAX_PICTURE_BYTES, MAX_RETAINED_PICTURES


def picture(level, size=(16, 16)):
    stream = BytesIO()
    Image.new("RGB", size, (level, level, level)).save(stream, "JPEG")
    return stream.getvalue()


def one_pad():
    game = FlashSequence("yellow")
    game.pads = {"yellow": (3, 3)}
    return game


class ReusedPictureTests(unittest.TestCase):
    def test_reclassifies_a_repeat_using_the_current_levels(self):
        game = one_pad()
        medium, dark = picture(150), picture(65)
        with patch.object(flash_sequence, "thumbnail", wraps=flash_sequence.thumbnail) as decode:
            self.assertEqual(game.read_lights(medium), ())
            self.assertEqual(game.read_lights(dark), ())
            self.assertEqual(game.read_lights(memoryview(medium).tobytes()), ("yellow",))
            self.assertEqual(decode.call_count, 2)

    def test_recent_repeat_survives_eviction(self):
        game = one_pad()
        pictures = [picture(50 + i * 12) for i in range(MAX_RETAINED_PICTURES + 1)]
        for jpeg in pictures[:-1]:
            game.read_lights(jpeg)
        game.read_lights(pictures[0])
        game.read_lights(pictures[-1])
        self.assertEqual(len(game.pad_readings), MAX_RETAINED_PICTURES)
        self.assertIn(pictures[0], game.pad_readings)
        self.assertNotIn(pictures[1], game.pad_readings)

    def test_large_and_mutable_inputs_keep_their_pixel_path(self):
        game = one_pad()
        medium = picture(150)
        large = medium + bytes(MAX_PICTURE_BYTES)
        for jpeg in (large, bytearray(picture(65)), large):
            game.read_lights(jpeg)
        self.assertEqual(game.last_levels, ("yellow",))
        self.assertFalse(game.pad_readings)

    def test_dimension_change_stops_a_calibrated_board(self):
        game = one_pad()
        game.read_lights(picture(150))
        self.assertEqual(game.read_lights(picture(150, (32, 16))), ())
        self.assertEqual(game.phase, "stopped")
        self.assertFalse(one_pad().pad_readings)
