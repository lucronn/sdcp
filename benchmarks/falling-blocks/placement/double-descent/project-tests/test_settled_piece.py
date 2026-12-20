import unittest

import numpy as np

from falling_blocks import newly_settled


class SettledTests(unittest.TestCase):
    def setUp(self):
        self.pile = {(0, 19), (1, 19)}
        self.square = {(0, 17), (1, 17), (0, 18), (1, 18)}
        self.bar = {(x, 1) for x in range(3, 7)}
        self.before = self.pile | self.square | self.bar
        self.paint = np.full((20, 10, 3), (30, 150, 220), dtype=np.uint8)

    def after(self, dx=0, dy=1):
        return self.pile | self.square | {(x + dx, y + dy) for x, y in self.bar}

    def test_one_or_two_rows_of_vertical_movement(self):
        for distance in (1, 2):
            self.assertEqual(
                newly_settled(
                    self.before, self.after(dy=distance), self.pile, self.paint, 20
                ),
                self.square,
            )

    def test_ambiguous_movement_keeps_the_previous_pile(self):
        for dx, dy in ((0, 0), (1, 1), (0, 3)):
            self.assertIsNone(
                newly_settled(
                    self.before, self.after(dx, dy), self.pile, self.paint, 20
                )
            )

    def test_support_and_uniform_color_are_required(self):
        self.assertIsNone(
            newly_settled(
                self.before - self.pile, self.after() - self.pile, set(), self.paint, 20
            )
        )
        self.paint[17, 1] = [255, 0, 255]
        self.assertIsNone(
            newly_settled(self.before, self.after(), self.pile, self.paint, 20)
        )
