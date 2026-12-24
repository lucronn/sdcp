import unittest
from unittest.mock import patch

from agent import UnfamiliarGame


LINE=('click an empty cell.', 'you are x. form three in a row, column or diagonal on a 3 by 3 board against the computer.')
MAZE=('use wasd to move; turn left and right with the arrow keys.', 'find the green exit in this first-person maze.')
RIVER=('use the arrow keys to move.', 'cross the traffic and river using the logs.')
FLASH=('click the blue pad to start. click pads in order.', 'repeat each sequence of flashing pads.')


def combine(*briefs):
    return tuple(' '.join(part) for part in zip(*briefs))


class FirstReaderTests(unittest.TestCase):
    def test_multiple_matching_briefs_keep_decision_priority(self):
        game=UnfamiliarGame()
        with patch('corridor.navigation_brief', side_effect=AssertionError('unused maze reader')):
            game.configure(*combine(LINE,MAZE,RIVER))
        self.assertIsNotNone(game.lines)
        with patch('moving_lanes.crossing_keys', side_effect=AssertionError('unused river reader')):
            game.configure(*combine(MAZE,RIVER))
        self.assertIsNone(game.lines)
        self.assertIsNotNone(game.corridor)
        with patch('minefield.minefield_rules', side_effect=AssertionError('unused minefield reader')):
            game.configure(*RIVER)
        self.assertIsNone(game.corridor)
        self.assertIsNotNone(game.crossing)

    def test_downstream_brief_and_return_to_previous_game_start_fresh(self):
        game=UnfamiliarGame()
        game.configure(*RIVER)
        first=game.crossing
        game.configure(*FLASH)
        self.assertIsNone(game.crossing)
        self.assertIsNotNone(game.flash)
        game.configure(*RIVER)
        self.assertIsNot(game.crossing,first)
        self.assertIsNone(game.crossing.painted)
        game.configure('move with arrow keys.','visit the garden.')
        self.assertIsNone(game.crossing)
        self.assertIsNone(game.flash)
        self.assertIsNotNone(game.grid)
