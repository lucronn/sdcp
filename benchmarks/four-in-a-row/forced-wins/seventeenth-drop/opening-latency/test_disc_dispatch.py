"""Switching games must rebuild the new reader, including after the fast disc path."""
import unittest
from unittest.mock import patch

from agent import UnfamiliarGame


class DiscDispatchTests(unittest.TestCase):
    def test_switches_into_and_out_of_the_disc_reader(self):
        game = UnfamiliarGame()
        discs = ('click a column to drop a disc. you move first.',
                 'connect four discs horizontally, vertically or diagonally.')
        flash = ('click the blue pad to start. click pads in order.', 'repeat each sequence of flashing pads.')
        game.configure(*flash)
        old_flash = game.flash
        self.assertIsNotNone(old_flash)
        with patch('corridor.navigation_brief', side_effect=AssertionError('Preparing an unused reader')):
            game.configure(*discs)
        first = game.columns
        self.assertIsNotNone(first)
        game.configure(*flash)
        self.assertIsNone(game.columns)
        self.assertIsNot(game.flash, old_flash)
        game.configure(*discs)
        self.assertIsNot(game.columns, first)
        self.assertIsNone(game.columns.grid)
