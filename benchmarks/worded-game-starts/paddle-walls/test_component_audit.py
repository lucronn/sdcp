import unittest

import numpy as np
from component_audit import locate_component, single_ball
from score import Episode, HERE, measure, read


class BallFootprintTests(unittest.TestCase):
    def test_one_ball_and_separate_compression_specks(self):
        mask = np.zeros((40, 80), dtype=bool)
        mask[4:9, 7:12] = True
        mask[17, 63:65] = True
        self.assertEqual(single_ball(mask), (9, 6))

    def test_two_balls_and_only_noise_give_no_reading(self):
        mask = np.zeros((40, 80), dtype=bool)
        mask[1, 1] = True
        self.assertIsNone(single_ball(mask))
        mask[4:9, 7:12] = mask[20:25, 60:65] = True
        self.assertIsNone(single_ball(mask))

    def test_unchanged_title_screen_produces_no_contacts(self):
        starts = HERE.parent
        old = read(starts / "identity.json")["installed"]
        result = measure(Episode(starts / "bricks-installed", old), locate_component)
        self.assertEqual(result["frames"], 596)
        self.assertEqual(result["events"], [])
