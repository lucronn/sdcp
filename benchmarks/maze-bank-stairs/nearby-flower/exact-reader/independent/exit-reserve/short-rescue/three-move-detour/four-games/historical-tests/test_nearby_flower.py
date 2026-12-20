"""Staying beside the exit needs both spare charge and a supported catch."""
import unittest

from agent import bank_adjacent_stairs


class NearbyFlowerTests(unittest.TestCase):
    def decide(self, charge, *, radius=1, flip=False):
        cells = list('#' * 600)
        player = 310
        stairs = player - 1
        for y in range(-radius, radius + 1):
            for x in range(-3, 4):
                cells[player + 30*y + x] = '.'
        cells[player], cells[stairs] = '@', '>'
        cells[stairs + (30 if flip else -30)] = 'f'
        key = 'ArrowDown' if flip else 'ArrowUp'
        return bank_adjacent_stairs(cells, player, stairs, charge, key)

    def test_approach_with_charge_for_the_return(self):
        self.assertEqual(self.decide(4), 'ArrowUp')
        self.assertEqual(self.decide(4, flip=True), 'ArrowDown')

    def test_return_would_spend_the_last_unit(self):
        self.assertEqual(self.decide(3), 'ArrowLeft')

    def test_adjacent_flower_but_no_three_move_intercept(self):
        self.assertEqual(self.decide(12, radius=3), 'ArrowLeft')
