"""Exercise the boundary at the first road pixel and just beyond it."""
import unittest
from PIL import Image, ImageDraw
from agent import scoring_lane_blocked_twice


class CameraHorizonTests(unittest.TestCase):
    def setUp(self):
        self.line = Image.new('L', (256, 256))
        ImageDraw.Draw(self.line).rectangle((126, 0, 129, 255), fill=255)
        self.boxes = [(123, 151, 134, 164), (120, 96, 131, 109), (132, 53, 143, 65)]

    def test_final_footprint_on_first_visible_row(self):
        self.assertTrue(scoring_lane_blocked_twice(self.boxes, (128, 188, 0), 4, 6, self.line))
        self.assertFalse(scoring_lane_blocked_twice(self.boxes, (128, 187, 0), 4, 6, self.line))

    def test_queue_changes_visible_distance(self):
        self.assertTrue(scoring_lane_blocked_twice(self.boxes, (128, 212, 0), 8, 6, self.line))
        self.assertFalse(scoring_lane_blocked_twice(self.boxes, (128, 212, 0), 8, 7, self.line))
