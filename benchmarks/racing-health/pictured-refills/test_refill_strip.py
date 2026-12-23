import unittest

from PIL import Image, ImageDraw
from agent import race_pickups_under_score


class RefillStripTests(unittest.TestCase):
    def test_road_and_strokes_are_separate(self):
        blue = Image.new('L', (256, 256))
        draw = ImageDraw.Draw(blue)
        draw.line((15, 12, 22, 12, 18, 21), fill=255, width=2)
        draw.rectangle((38, 14, 45, 21), fill=255)
        draw.line((80, 14, 95, 14), fill=255)
        original = blue.tobytes()
        result = race_pickups_under_score(blue)
        self.assertIsNone(result.crop((12, 8, 28, 24)).getbbox())
        self.assertEqual(result.crop((38, 14, 46, 22)).getextrema(), (255, 255))
        self.assertEqual(result.crop((79, 8, 100, 24)), blue.crop((79, 8, 100, 24)))
        self.assertEqual(original, blue.tobytes())

    def test_squares_on_each_strip_boundary(self):
        for x, y in ((5, 10), (59, 13), (36, 3), (46, 20), (52, 12)):
            with self.subTest(x=x, y=y):
                blue = Image.new('L', (256, 256))
                ImageDraw.Draw(blue).rectangle((x, y, x+7, y+7), fill=255)
                self.assertEqual(blue, race_pickups_under_score(blue))

    def test_untouched_empty_strip(self):
        blue = Image.new('L', (256, 256))
        ImageDraw.Draw(blue).rectangle((0, 82, 3, 89), fill=255)
        self.assertIs(blue, race_pickups_under_score(blue))
