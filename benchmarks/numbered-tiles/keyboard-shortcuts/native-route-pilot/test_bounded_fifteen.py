"""4×4 route, fallback and strict-limit checks for the optional puzzle search."""

import unittest
from collections import deque
from unittest.mock import patch

import agent


class WalkingRouteTests(unittest.TestCase):
    def test_native_search_and_strict_length(self):
        goal = tuple(range(1, 16)) + (0,)
        pending = deque([goal])
        distance = {goal: 0}
        self.assertIsNotNone(agent.native_fifteen_search())
        for_pop = agent.slide_neighbors(4)
        while pending:
            board = pending.popleft()
            depth = distance[board]
            fallback = (15,) * (depth + 2)
            path = agent.bounded_fifteen_route(board, fallback)
            self.assertEqual(len(path), depth)
            state = list(board)
            blank = state.index(0)
            for cell in path:
                self.assertIn(cell, for_pop[blank])
                state[blank], state[cell] = state[cell], state[blank]
                blank = cell
            self.assertEqual(tuple(state), goal)
            self.assertIs(agent.bounded_fifteen_route(board, path), path)
            if depth == 7:
                continue
            blank = board.index(0)
            for cell in for_pop[blank]:
                successor = list(board)
                successor[blank], successor[cell] = successor[cell], successor[blank]
                after = tuple(successor)
                if after not in distance:
                    distance[after] = depth + 1
                    pending.append(after)
        self.assertEqual(len(distance), 414)

    def test_unavailable_library_keeps_original(self):
        board = (*range(1, 14), 0, 14, 15)
        route = (14, 15)
        with patch.object(agent, "native_fifteen_search", return_value=None):
            self.assertIs(agent.bounded_fifteen_route(board, route), route)

    def test_invalid_board_and_malformed_native_result_use_fallback(self):
        fallback = (14, 15, 14, 15)
        self.assertIs(agent.bounded_fifteen_route((0,) * 16, fallback), fallback)
        board = (*range(1, 14), 0, 14, 15)

        def impossible(tiles, limit, output, capacity):
            output[0] = 0
            return 1

        with patch.object(agent, "native_fifteen_search", return_value=impossible):
            self.assertIs(agent.bounded_fifteen_route(board, fallback), fallback)
