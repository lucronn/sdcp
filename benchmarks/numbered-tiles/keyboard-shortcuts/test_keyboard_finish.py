import unittest
from collections import deque
from types import SimpleNamespace
from unittest.mock import patch

import agent


class KeyboardFinishTest(unittest.TestCase):
    def test_neighbors_stay_on_the_numbered_board(self):
        for side in (3, 4):
            for cell, neighbors in enumerate(agent.slide_neighbors(side)):
                self.assertEqual(set(neighbors), {other for other in range(side*side)
                    if abs(other//side-cell//side) + abs(other%side-cell%side) == 1})

    def test_confirmed_keyboard_step_uses_only_a_shorter_finish(self):
        solved = tuple(range(1, 16)) + (0,)
        board = solved[:-2] + (0, 15)
        for keyboard, expected, should_search in ((True, board, True), (False, board, False),
                                                (True, solved, False)):
            player = agent.OrderedPuzzle(keyboard=keyboard)
            player.grid = ((20, 60, 100, 140), (20, 60, 100, 140))
            player.moves = deque((13, 14, 15))
            player.before = solved
            player.expected = expected
            if keyboard:
                player.arrows.sense = 1
            obs = SimpleNamespace(last_action={}, frame=8, info={'width':160,'height':160})
            with patch.object(agent, 'ordered_board', return_value=board), \
                 patch.object(agent, 'shorter_slide_tail', wraps=agent.shorter_slide_tail) as search:
                action = player.decide(SimpleNamespace(width=160,height=160), obs)
                self.assertEqual(should_search, any(c.args[-1] == 1200 for c in search.call_args_list))
            if should_search:
                self.assertEqual(action, ('press_key', {'key':'ArrowRight'}))
                self.assertEqual(player.expected, solved)

    def test_unmoved_board_keeps_the_pending_route(self):
        p = agent.OrderedPuzzle(keyboard=True)
        p.grid = ((0,1,2,3),) * 2
        p.before = tuple(range(16))
        p.moves = deque((4,8))
        p.arrows.sense = -1
        with patch.object(agent,'ordered_board', return_value=p.before), \
             patch.object(agent,'shorter_slide_tail', side_effect=AssertionError('unchanged board')):
            self.assertEqual(p.decide(None, SimpleNamespace(last_action={})), ('skip', {}))
        self.assertEqual(list(p.moves), [4,8])
