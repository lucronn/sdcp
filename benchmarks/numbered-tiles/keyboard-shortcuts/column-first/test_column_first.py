from collections import deque
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

import agent


class ColumnRouteTests(TestCase):
    def test_mapped_solution_makes_legal_adjacent_swaps(self):
        # Use a real, already published puzzle photograph read by the separate scorer.
        board = (13, 3, 15, 5, 6, 11, 9, 0, 7, 2, 10, 12, 14, 4, 1, 8)
        row = agent.ordered_route(board, 4)
        gap = board.index(0)
        # A legal detour makes room for an alternate path in this contract test.
        neighbor = agent.slide_neighbors(4)[gap][0]
        incumbent = (neighbor, gap) * 72 + row
        result = agent.column_first_route(board, incumbent)
        self.assertLessEqual(len(result) + 8, len(incumbent))
        picture = list(board)
        for cell in result:
            self.assertEqual(abs(cell//4-gap//4) + abs(cell%4-gap%4), 1)
            picture[gap], picture[cell] = picture[cell], 0
            gap = cell
        self.assertEqual(picture, [*range(1, 16), 0])

    def test_preserve_fallback_and_first_seven_confirmations(self):
        board = (*range(1, 15), 0, 15)
        route = (15,)
        self.assertIs(agent.column_first_route(board, route), route)
        with patch.object(agent, "ordered_route", return_value=None):
            self.assertIs(agent.column_first_route(board, route), route)
        p = agent.OrderedPuzzle(keyboard=True)
        p.arrows.sense = 1
        p.grid = ((0, 1, 2, 3),) * 2
        obs = SimpleNamespace(frame=40, last_action={}, info={"width":160,"height":160})
        with (patch.object(agent, "ordered_board", return_value=board),
              patch.object(agent, "shorter_slide_tail", return_value=None),
              patch.object(agent, "column_first_route", side_effect=lambda _,r:r) as compare):
            for n in range(1,9):
                p.before = None
                p.expected = board
                p.moves = deque([15,14]*8)
                self.assertEqual(p.decide(None, obs), ("press_key", {"key":"ArrowRight"}))
                self.assertEqual(compare.call_count, n//8)
            p.before = board
            self.assertEqual(p.decide(None, obs), ("skip", {}))
            self.assertEqual(p.confirmed_slides, 8)
