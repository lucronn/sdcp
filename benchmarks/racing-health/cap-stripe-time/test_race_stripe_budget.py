import unittest

from agent import keep_wider_racing_turn


class RaceStripeBudgetTests(unittest.TestCase):
    def test_spending_three_of_four_ticks_keeps_the_ordinary_turn(self):
        self.assertFalse(keep_wider_racing_turn(128, 127.5, (0, 2, 0, 0), (2, 2, 3, 3), True, 4))

    def test_spending_exactly_half_still_requires_a_clear_sustained_escape(self):
        plans = (128, 127.5, (0, 0, 2, 0), (0, 2, 2, 3))
        self.assertTrue(keep_wider_racing_turn(*plans, True, 4))
        self.assertFalse(keep_wider_racing_turn(*plans, True, 3))
        self.assertFalse(keep_wider_racing_turn(*plans, False, 4))

    def test_odd_length_uses_the_actual_program_size(self):
        self.assertFalse(keep_wider_racing_turn(128, 127.5, (0, 0, 0), (2, 2, 0), True, 3))
        self.assertTrue(keep_wider_racing_turn(128, 127.5, (0, 0, 0), (0, 2, 2), True, 3))

    def test_two_programs_that_both_score_keep_the_clearer_turn(self):
        self.assertTrue(keep_wider_racing_turn(128, 127.5, (0, 0, 0, 1), (1, 0, 0, 0), True, 4))
