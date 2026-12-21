import unittest
from unittest.mock import patch

from agent import ARROWS, SlidingPuzzle


class GridRecoveryTests(unittest.TestCase):
    def run_pictures(self, samples, times):
        player = SlidingPuzzle(ARROWS)
        player.confirmed_geometry = (145, 208, 74, 74, 65)
        with (
            patch("agent.sliding_geometry", return_value=None),
            patch("agent.sliding_board", side_effect=samples),
            patch("agent.slide_direction", return_value=0),
        ):
            return [player.decide(object(), t)[0] for t in times]

    def test_requires_two_complete_matching_current_pictures(self):
        a = (2, 1) + (0,) * 14
        b = (1, 2) + (0,) * 14
        self.assertEqual(
            self.run_pictures([a, b, b], [1, 1.2, 1.4]), ["skip", "skip", "press_key"]
        )

    def test_broken_reading_and_gap_restart_confirmation(self):
        a = (2, 1) + (0,) * 14
        self.assertEqual(
            self.run_pictures([a, None, a, a, a], [1, 1.2, 1.4, 2.0, 2.2]),
            ["skip", "skip", "skip", "skip", "press_key"],
        )


if __name__ == "__main__":
    unittest.main()
