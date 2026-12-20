"""The adjacent-stairs decision at the charge and observation boundaries."""
import unittest

from agent import bank_adjacent_stairs


class StairChargeTests(unittest.TestCase):
    def direction(self, corridor, charge):
        cells = list('#' * 600)
        cells[305:305 + len(corridor)] = corridor
        return bank_adjacent_stairs(cells, cells.index('@'), cells.index('>'), charge, 'ArrowRight')

    def test_refill_on_last_unit_is_reachable(self):
        self.assertEqual(self.direction('>@..b.', 3), 'ArrowRight')

    def test_unreachable_refill_leaves_charge_for_next_room(self):
        self.assertEqual(self.direction('>@..b.', 2), 'ArrowLeft')

    def test_next_move_can_pick_up_a_moving_flower(self):
        self.assertEqual(self.direction('>@..f.', 3), 'ArrowRight')

    def test_direct_pickup(self):
        self.assertEqual(self.direction('>@f..', 2), 'ArrowRight')

    def test_incomplete_board_and_distant_stairs(self):
        self.assertEqual(self.direction('>@..?', 2), 'ArrowRight')
        self.assertEqual(self.direction('>..@...', 2), 'ArrowRight')
