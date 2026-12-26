import unittest

from forecast import matched


class NativeLandmarkTests(unittest.TestCase):
    def test_same_column_repetitions_cannot_be_resolved_by_nearest_neighbor(self):
        old = ((20, 25, 29, 34), (20, 65, 29, 74))
        new = ((20, 31, 29, 40), (20, 71, 29, 80))
        self.assertEqual(matched(old, new), {})
        self.assertEqual(matched(old[:1], new), {})
        self.assertEqual(matched(old, new[:1]), {})

    def test_observed_downward_motion_with_raster_rounding(self):
        old = ((50, 35, 60, 45), (130, 60, 141, 71))
        new = ((131, 69, 141, 79), (50, 43, 60, 54))
        self.assertEqual(matched(old, new), {0: 1, 1: 0})
        self.assertEqual(matched(old, old), {})
