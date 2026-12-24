"""Boundary cases for the ordinary racer's photographed horizontal refill test."""

import unittest

from agent import straight_refill_column


class RefillPathTest(unittest.TestCase):
    def test_both_directions_and_arrival_clock(self):
        shifts = [24, 30, 36, 42]
        blocked = {70: 0, 64: 0, 58: 0}
        for column in (0, 4):
            with self.subTest(column=column):
                self.assertTrue(
                    straight_refill_column(
                        column, 2, 100, shifts, blocked, {64: 1 << column}
                    )
                )
                self.assertFalse(
                    straight_refill_column(
                        column, 2, 100, shifts, blocked, {58: 1 << column}
                    )
                )

    def test_each_step_requires_a_clear_measured_footprint(self):
        shifts = [0, 6, 12]
        healing = {88: 1 << 4}
        for blocked in ({94: 1 << 3, 88: 0}, {94: 0, 88: 1 << 4}, {88: 0}, {94: 0}):
            self.assertFalse(
                straight_refill_column(4, 2, 100, shifts, blocked, healing)
            )
        self.assertFalse(straight_refill_column(2, 2, 100, shifts, {}, {}))
        self.assertFalse(straight_refill_column(5, 2, 100, shifts, {}, {}))
