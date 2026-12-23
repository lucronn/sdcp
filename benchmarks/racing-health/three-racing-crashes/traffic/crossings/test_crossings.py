"""Exercise measured scoring columns, encounter order and ambiguous evidence."""
import unittest
from PIL import Image, ImageDraw
from agent import scoring_lane_blocked_twice


class CrossingTests(unittest.TestCase):
    def setUp(self):
        self.line = Image.new('L', (256, 256))
        ImageDraw.Draw(self.line).rectangle((126, 0, 129, 255), fill=255)
        self.solid = [(124, 158, 135, 169), (121, 97, 130, 109)]
        self.partial = (133, 65, 147, 79)

    def check_road(self, boxes, car=(128, 220, 0), line=None):
        return scoring_lane_blocked_twice(boxes, car, 4, 6, self.line if line is None else line)

    def test_nearest_two_each_block_the_stripe(self):
        self.assertTrue(self.check_road([self.partial, *self.solid]))
        self.assertTrue(self.check_road([*self.solid, self.partial]))

    def test_middle_gap_preserves_scoring_route(self):
        self.assertFalse(self.check_road([self.solid[0], (136, 97, 145, 109), (122, 65, 131, 79)]))

    def test_missing_third_encounter_or_stripe(self):
        self.assertFalse(self.check_road(self.solid))
        self.assertFalse(self.check_road([*self.solid, self.partial], line=Image.new('L', (256, 256))))

    def test_adjacent_components_are_one_encounter(self):
        self.assertFalse(self.check_road([*self.solid, (124, 141, 135, 155)]))
        self.assertTrue(self.check_road([*self.solid, self.partial, (124, 141, 135, 155)]))

    def test_beyond_the_horizon_or_car_column(self):
        for extra in ((124, 0, 135, 16), (124, 211, 135, 220), (140, 65, 148, 79)):
            self.assertFalse(self.check_road([*self.solid, extra]))
