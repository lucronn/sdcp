import unittest

from PIL import Image, ImageDraw, ImageOps

from paddle import Shape, moving_ball, rail_limits


class PicturedRailTests(unittest.TestCase):
    def setUp(self):
        self.guard = Shape(88, 110, 25, 5)
        self.page = Image.new("L", (220, 140), 185)
        self.paint = ImageDraw.Draw(self.page)
        for y in range(70, 110, 7):
            self.paint.line((2, y, 217, y + 3), fill=192)

    def test_pairs_enclose_the_paddle_in_either_polarity(self):
        for x in (33, 165):
            self.paint.rectangle((x, 50, x + 4, 121), fill=30)
        self.assertEqual(rail_limits(self.page, self.guard), (37.5, 164.5))
        self.assertEqual(rail_limits(ImageOps.invert(self.page), self.guard), (37.5, 164.5))

    def test_single_short_and_ambiguous_rails_are_ineligible(self):
        self.paint.rectangle((33, 50, 37, 121), fill=30)
        self.assertIsNone(rail_limits(self.page, self.guard))
        self.paint.rectangle((165, 100, 169, 121), fill=30)
        self.assertIsNone(rail_limits(self.page, self.guard))
        for x in (165, 190):
            self.paint.rectangle((x, 50, x + 4, 121), fill=30)
        self.assertIsNone(rail_limits(self.page, self.guard))

    def test_outgoing_ball_requires_motion_away_from_the_paddle(self):
        old, new = [Shape(80, 90, 5, 5)], [Shape(87, 83, 5, 5)]
        self.assertIsNone(moving_ball(old, new, self.guard, self.page.size))
        self.assertEqual(moving_ball(old, new, self.guard, self.page.size, departing=True), (old[0], new[0]))
        self.assertIsNone(moving_ball(new, new, self.guard, self.page.size, departing=True))
