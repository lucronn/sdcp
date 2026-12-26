"""Check retries at the observation boundary on a previously played board."""
from collections import deque
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import agent


BOARD = (1, 2, 4, 11, 7, 3, 0, 8, 13, 10, 12, 5, 15, 6, 14, 9)
TAIL = (5, 9, 10, 11, 7, 3, 2, 6, 10, 9, 13, 12, 8, 9, 13, 14, 10, 9, 5, 6, 7,
        11, 10, 14, 15, 11, 10, 14, 13, 9, 5, 4, 8, 9, 10, 6, 5, 4, 8, 9, 13, 14, 15)


class ConfirmedRouteTests(unittest.TestCase):
    def setUp(self):
        self.player = agent.OrderedPuzzle(keyboard=True)
        self.player.grid = ((1, 2, 3, 4), (1, 2, 3, 4))
        self.player.arrows.sense = 1
        self.player.confirmed_slides = 3
        self.player.retry_native_route = True
        self.player.expected = BOARD
        self.player.moves = deque(TAIL)
        self.obs = SimpleNamespace(frame=236, last_action={})

    def test_fourth_confirmed_slide_finds_a_complete_shorter_finish(self):
        with patch.object(agent, "ordered_board", return_value=BOARD):
            self.assertEqual(self.player.decide(None, self.obs)[0], "press_key")
        self.assertEqual(self.player.confirmed_slides, 4)
        self.assertFalse(self.player.retry_native_route)
        self.assertEqual(len(self.player.moves) + 1, 39)
        state = list(self.player.expected)
        blank = state.index(0)
        for cell in self.player.moves:
            self.assertIn(cell, agent.slide_neighbors(4)[blank])
            state[blank], state[cell] = state[cell], state[blank]
            blank = cell
        self.assertEqual(state, [*range(1, 16), 0])

    def test_still_picture_cannot_use_a_retry(self):
        self.player.before = BOARD
        with patch.object(agent, "ordered_board", return_value=BOARD), patch.object(agent, "bounded_fifteen_route") as search:
            self.assertEqual(self.player.decide(None, self.obs), ("skip", {}))
            search.assert_not_called()
        self.assertEqual(self.player.confirmed_slides, 3)
        self.assertEqual(tuple(self.player.moves), TAIL)

    def test_missing_helper_disables_retries_and_preserves_moves(self):
        with patch.object(agent, "native_fifteen_search", return_value=None):
            self.assertIs(self.player.try_native_route(BOARD, TAIL), TAIL)
        self.assertFalse(self.player.retry_native_route)
