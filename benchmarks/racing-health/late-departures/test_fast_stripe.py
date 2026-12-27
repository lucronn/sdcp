from types import SimpleNamespace
import unittest

from PIL import Image

from agent import conflicting_stripe, race_colors


class StripeEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.image = Image.new('RGB', (256, 256), (230, 202, 155))
        self.image.paste((40, 200, 80), (126, 0, 130, 256))
        self.obs = SimpleNamespace(frame=80, info={'grid_frames': 4}, program=[])

    def reject(self, x=118, speed=66):
        return conflicting_stripe(race_colors(self.image), (x, 240, .6), self.obs, speed)

    def test_both_sides_of_green_stripe(self):
        self.assertTrue(self.reject())
        self.assertTrue(self.reject(x=137))
        self.assertFalse(self.reject(x=121))
        self.assertFalse(self.reject(x=134))

    def test_last_reachable_row_and_grid_limits(self):
        self.assertFalse(self.reject(speed=51.4))
        self.assertTrue(self.reject(speed=51.6))
        for cadence in (0, 9):
            self.obs.info['grid_frames'] = cadence
            self.assertFalse(self.reject(speed=300))

    def test_purple_and_unreadable_road(self):
        self.image.paste((166, 20, 220), (126, 0, 130, 256))
        self.assertFalse(self.reject())
        self.image.paste((230, 202, 155), (0, 0, 256, 256))
        self.assertFalse(self.reject())

    def test_too_little_green_and_ambiguous_center(self):
        self.image.paste((230, 202, 155), (126, 48, 130, 73))
        self.assertFalse(self.reject())
        self.image.paste((40, 200, 80), (126, 72, 130, 73))
        self.assertTrue(self.reject())
        self.image.paste((40, 200, 80), (90, 0, 94, 256))
        self.assertFalse(self.reject())

    def test_committed_steering_even_if_net_motion_is_zero(self):
        self.obs.program = [
            {'start_frame': 80, 'end_frame': 81, 'keys': ['ArrowLeft']},
            {'start_frame': 81, 'end_frame': 82, 'keys': ['ArrowRight']},
        ]
        self.assertFalse(self.reject())
        self.obs.frame = 82
        self.assertTrue(self.reject())
