from dataclasses import replace
from types import SimpleNamespace
import unittest

from agent import CrossingRoutes, DungeonMovePair, DungeonNavigator


class RecalledCorridorTests(unittest.TestCase):
    def setUp(self):
        self.memory = CrossingRoutes()
        self.memory.steps = []
        self.memory.follow = (({(31,)}, 'ArrowRight', -1), ({(32,)}, 'ArrowDown', 5))
        board = list('#' * 600)
        board[31], board[32], board[62] = '@', '.', 'b'
        self.pair = DungeonMovePair(8, (1600, 1000), (3, 31, 4, 46), ''.join(board),
                                    32, 62, 'ArrowDown', recalled=True)

    def test_checks_both_directions_the_intermediate_square_and_battery_cost(self):
        self.assertTrue(self.memory.supports_pair(self.pair))
        for pair in (replace(self.pair, middle=33), replace(self.pair, second_key='ArrowRight'),
                     replace(self.pair, board=self.pair.board.replace('b', '.'))):
            self.assertFalse(self.memory.supports_pair(pair))
        self.memory.follow = (self.memory.follow[0], ({(33,)}, 'ArrowDown', 5))
        self.assertFalse(self.memory.supports_pair(self.pair))

    def test_a_single_remaining_arrow_cannot_authorize_two(self):
        self.memory.steps.append(self.memory.follow[0])
        self.assertFalse(self.memory.supports_pair(self.pair))

    def test_a_lost_picture_before_dispatch_cancels_the_second_arrow(self):
        navigator = DungeonNavigator()
        navigator.corridor = self.pair
        obs = SimpleNamespace(frame=12, info=dict(width=1600, height=1000, fps=20, grid_frames=4),
                              last_action=dict(tool='press_key', ok=True, frame=12, run_frame=10, received_frame=11))
        self.assertIsNone(navigator.corridor_action(obs, list(self.pair.board), self.pair.state))
        self.assertIsNone(navigator.corridor)
