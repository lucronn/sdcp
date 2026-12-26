import unittest
from unittest.mock import patch

from PIL import Image, ImageDraw

from agent import PreviousGridSearch, sampled_square_faces, sliding_geometry


class RepeatedGridTests(unittest.TestCase):
    def test_negative_search_and_mutated_source(self):
        picture = Image.new("RGB", (100, 100))
        last = PreviousGridSearch()
        with patch("agent.sampled_square_faces", wraps=sampled_square_faces) as search:
            self.assertIsNone(sliding_geometry(picture, last))
            self.assertIsNone(sliding_geometry(picture.copy(), last))
            self.assertEqual(search.call_count, 1)
            picture.putpixel((0, 0), (255, 0, 0))
            self.assertIsNone(sliding_geometry(picture, last))
            self.assertEqual(search.call_count, 2)
            self.assertIsNone(sliding_geometry(Image.new("RGB", (80, 125)), last))
            self.assertEqual(search.call_count, 3)

    def test_layout_can_repeat_while_full_resolution_pixels_move(self):
        picture = Image.new("RGB", (340, 340), "black")
        draw = ImageDraw.Draw(picture)
        for y in range(4):
            for x in range(4):
                a, b = 10 + 80*x, 10 + 80*y
                draw.rectangle((a, b, a+71, b+71), fill="#cbb88b")
        picture.putpixel((0, 0), (16, 0, 0))
        shifted = picture.copy()
        shifted.putpixel((0, 0), (0, 0, 0))
        shifted.putpixel((1, 0), (16, 0, 0))
        last = PreviousGridSearch()
        with patch("agent.sampled_square_faces", wraps=sampled_square_faces) as search:
            expected = sliding_geometry(picture, last)
            self.assertIsNotNone(expected)
            self.assertEqual(sliding_geometry(shifted, last), expected)
            self.assertEqual(search.call_count, 1)

    def test_non_rgb_oversized_and_separate_players(self):
        a, b = PreviousGridSearch(), PreviousGridSearch()
        with patch("agent.sampled_square_faces", return_value=[]) as search:
            small = Image.new("RGB", (100, 100))
            sliding_geometry(small, a)
            sliding_geometry(small, b)
            self.assertEqual(search.call_count, 2)
            for image in (Image.new("L", (100, 100)), Image.new("RGB", (1024, 1024))):
                sliding_geometry(image, a)
                sliding_geometry(image, a)
                self.assertIsNone(a.sample)
            self.assertEqual(search.call_count, 6)
            sliding_geometry(small, b)
            self.assertEqual(search.call_count, 6)
