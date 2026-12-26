import unittest
from unittest.mock import patch

from PIL import Image, ImageDraw
import agent


class MergeFaceReadings(unittest.TestCase):
    def test_changed_bytes_dimensions_and_new_player_take_new_readings(self):
        face = Image.new("RGB", (60, 54), "white")
        player = agent.SlidingPuzzle(agent.ARROWS)
        changed = face.copy()
        changed.putpixel((41, 9), (253, 255, 255))
        reshaped = Image.frombytes("RGB", (54, 60), face.tobytes())
        with patch.object(agent, "slide_number", wraps=agent.slide_number) as original:
            for cell in (face, face.copy(), changed, reshaped):
                self.assertEqual(player.read_number(cell), 0)
            self.assertEqual(original.call_count, 3)
            self.assertEqual(agent.SlidingPuzzle(agent.ARROWS).read_number(face), 0)
            self.assertEqual(original.call_count, 4)

    def test_ambiguous_oversized_and_wide_retry(self):
        player = agent.SlidingPuzzle(agent.ARROWS)
        unknown = Image.new("RGB", (60, 54), "white")
        ImageDraw.Draw(unknown).rectangle((0, 4, 11, 38), fill="black")
        for _ in range(2):
            self.assertIsNone(player.read_number(unknown))
            self.assertEqual(player.read_number(Image.new("RGB", (74,74))), 0)
        self.assertEqual(player.recognized_tiles, {})
        wider = Image.new("RGB", (62,54), "white")
        self.assertEqual(player.read_number(wider), 0)
        self.assertIsNone(player.read_number(unknown))

    def test_maximum_retained_faces_and_pixels(self):
        player = agent.SlidingPuzzle(agent.ARROWS)
        for i in range(65):
            player.read_number(Image.new("RGB", (64, 64), (i,)*3))
        self.assertEqual(len(player.recognized_tiles), 64)
        self.assertLessEqual(sum(len(k[-1]) for k in player.recognized_tiles), 1024*1024)
