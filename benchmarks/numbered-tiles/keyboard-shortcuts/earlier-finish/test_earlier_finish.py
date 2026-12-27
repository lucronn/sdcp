"""Complete finishes, the strict incumbent and a failed native extension."""
import ctypes
import unittest
from unittest.mock import patch

import agent


# First calibrated board in the earlier gap-arrow recording.
BOARD = (7, 12, 13, 10, 3, 11, 4, 0, 1, 9, 15, 5, 2, 8, 6, 14)


class EarlierFinishTests(unittest.TestCase):
    def test_estimated_route_is_checked_and_keeps_exact_retries(self):
        known = agent.ordered_route(BOARD, 4)
        self.assertEqual(len(known), 80)
        player = agent.OrderedPuzzle(keyboard=True)
        route = player.try_native_route(BOARD, known)
        self.assertIsInstance(route, agent.EstimatedFifteenRoute)
        self.assertTrue(player.retry_native_route)
        self.assertLess(len(route), len(known))
        state = list(BOARD)
        blank = state.index(0)
        for cell in route:
            self.assertIn(cell, agent.slide_neighbors(4)[blank])
            state[blank], state[cell] = state[cell], 0
            blank = cell
        self.assertEqual(state, [*range(1, 16), 0])

    def test_estimator_respects_bound_capacity_and_invalid_boards(self):
        estimate = agent.native_fifteen_search(estimate=True)
        self.assertIsNotNone(estimate)
        near = (ctypes.c_int * 16)(*range(1, 14), 0, 14, 15)
        output = (ctypes.c_int * 3)(-7, -7, -7)
        self.assertEqual(estimate(near, 2, output, 3), -1)
        self.assertEqual(estimate(near, 3, output, 1), -1)
        self.assertEqual(estimate((ctypes.c_int * 16)(), 3, output, 3), -1)
        self.assertEqual(list(output), [-7] * 3)
        self.assertEqual(estimate(near, 3, output, 2), 2)
        self.assertEqual(list(output), [14, 15, -7])

    def test_old_library_and_bad_alternatives_keep_the_complete_route(self):
        known = agent.ordered_route(BOARD, 4)

        def exhausted(*args):
            return -2

        def invalid(tiles, limit, output, capacity):
            output[0] = 16
            return 1

        def incomplete(tiles, limit, output, capacity):
            output[0] = 6
            return 1

        for alternative in (None, invalid, incomplete):
            with self.subTest(alternative=alternative):
                with patch.object(agent, "native_fifteen_search", side_effect=[exhausted, alternative]):
                    self.assertIs(agent.bounded_fifteen_route(BOARD, known), known)

    def test_exact_finish_does_not_call_estimator(self):
        near = (*range(1, 14), 0, 14, 15)
        exact = agent.native_fifteen_search()
        with patch.object(agent, "native_fifteen_search", return_value=exact) as native:
            self.assertEqual(agent.bounded_fifteen_route(near, (14, 15, 14, 15)), (14, 15))
            native.assert_called_once_with()
