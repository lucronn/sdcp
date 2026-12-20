import unittest

from agent import short_runner_jump


class ShortJumpTests(unittest.TestCase):
    def test_two_low_obstacles_moving_together_allow_the_shorter_jump(self):
        first = (0.25, 230, 0.14, 15)
        next_one = (0.86, 250, 0.19, 22)
        self.assertTrue(short_runner_jump([next_one, first], 23))
        self.assertTrue(short_runner_jump([next_one, (1.9, 200, 0.13, 16), first], 23))

    def test_short_hold_requires_a_distinct_nearby_second_obstacle_and_a_low_first(
        self,
    ):
        first = (0.25, 230, 0.14, 15)
        self.assertFalse(short_runner_jump([first], 23))
        for second in (
            (0.33, 230, 0.14, 15),
            (0.97, 230, 0.14, 15),
            (0.85, 310, 0.14, 15),
        ):
            self.assertFalse(short_runner_jump([first, second], 23))
        second = (0.85, 230, 0.14, 15)
        for first in ((0.25, 230, 0.24, 15), (0.25, 230, 0.14, 22)):
            self.assertFalse(short_runner_jump([first, second], 23))
