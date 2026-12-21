import unittest

from PIL import Image, ImageDraw, ImageOps

from paddle import PaddleLane, Shape, moving_ball, playing_rails, rail_limits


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

    def test_wall_contact_needs_a_fresh_matching_paddle(self):
        for x in (33, 165):
            self.paint.rectangle((x, 50, x + 4, 121), fill=30)
        lane = PaddleLane(self.page.size, (37.5, 164.5), self.guard,
                          ((109, 140), (110, 105), (111, 80)))
        unrelated = Shape(72, 12, 15, 4)
        self.assertIsNone(lane.read_guard(self.page, unrelated))
        for y, level in lane.stripes:
            self.paint.line((38, y, 61, y), fill=level)
        self.assertEqual(lane.read_guard(self.page, unrelated).x, 49.5)
        for y, level in lane.stripes:
            self.paint.line((141, y, 164, y), fill=level)
        self.assertIsNone(lane.read_guard(self.page, unrelated))
        self.paint.rectangle((33, 50, 37, 121), fill=185)
        self.assertIsNone(lane.read_guard(self.page, self.guard))

    def test_prefer_a_paddle_at_the_foot_of_a_textured_court(self):
        for y in range(50, 125):
            self.paint.line((0, y, 219, y), fill=165 + (y % 9) * 4)
        for x in (33, 165):
            self.paint.rectangle((x, 50, x + 4, 113), fill=30)
        self.assertEqual(playing_rails(self.page, self.guard), (37.5, 164.5))
        self.assertIsNone(playing_rails(self.page, Shape(92, 137, 20, 3)))
        self.paint.rectangle((39, 56, 162, 106), fill=180)
        self.assertIsNone(playing_rails(self.page, self.guard))
