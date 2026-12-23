import unittest

from agent import keep_wider_racing_turn


class RaceHealthBudgetTests(unittest.TestCase):
    def test_low_or_half_fill_retains_the_clear_escape(self):
        turn = (128, 127.5, (0, 2, 0, 0), (2, 2, 0, 3), True, 4)
        for health in (0.0, 5 / 13, 0.5):
            self.assertTrue(keep_wider_racing_turn(*turn, health))

    def test_above_half_declines_three_ticks_and_accepts_two(self):
        for health in (0.5001, 0.83, 1.0):
            self.assertFalse(keep_wider_racing_turn(128, 127.5, (0, 2, 0, 0), (2, 2, 3, 3), True, 4, health))
            self.assertTrue(keep_wider_racing_turn(128, 127.5, (0, 0, 2, 0), (0, 2, 2, 3), True, 4, health))

    def test_low_fill_does_not_waive_other_clearance_conditions(self):
        turn = (128, 127.5, (0, 2, 0, 0), (2, 2, 0, 3))
        self.assertFalse(keep_wider_racing_turn(*turn, False, 4, 0.3))
        self.assertFalse(keep_wider_racing_turn(*turn, True, 3, 0.3))
        self.assertFalse(keep_wider_racing_turn(128, 127.5, (0, 2, 0, 0), (2, 2, 4, 0), True, 4, 0.3))
