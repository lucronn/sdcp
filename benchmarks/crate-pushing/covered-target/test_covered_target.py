from dataclasses import replace
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from crate_puzzle import Board, CratePlayer

KEYS = ("ArrowRight", "ArrowDown", "ArrowLeft", "ArrowUp")
WAIT = "skip", {}


class CoveredTargetTest(TestCase):
    def setUp(self):
        self.player = CratePlayer(KEYS)
        self.before = Board(7, frozenset({8, 9, 10, 15, 16, 17, 22, 23, 24}),
                            frozenset(), frozenset({16}), 8)

    def turn(self, frame, board, receipt=None):
        obs = SimpleNamespace(frame=frame, image=str(frame).encode(), last_action=receipt)
        with patch("crate_puzzle.read_board", return_value=(board, None)):
            return self.player.decide(obs)

    def receipt(self, **updates):
        return dict(dict(frame=8, ok=True, tool="press_key", run_frame=5, received_frame=6), **updates)

    def test_only_an_accepted_move_and_visible_target_restore_the_goal(self):
        self.assertEqual(self.turn(4, self.before), ("press_key", {"key": "ArrowRight"}))
        after = replace(self.before, player=9, goals=frozenset({8}))
        self.turn(8, after, self.receipt())
        self.assertEqual(self.player.layout, (7, self.before.floor, frozenset({8})))

    def test_refusal_absent_mark_or_wrong_scene_withholds_recovery(self):
        after = replace(self.before, player=9, goals=frozenset({8}))
        for board, receipt in [(after, self.receipt(ok=False)), (after, self.receipt(run_frame=4)),
                               (replace(after, player=15), self.receipt()),
                               (replace(after, boxes=frozenset({17})), self.receipt()),
                               (replace(after, goals=frozenset({17})), self.receipt()),
                               (replace(after, floor=after.floor-{24}), self.receipt()),
                               (replace(after, goals=frozenset()), self.receipt())]:
            with self.subTest(board=board, receipt=receipt):
                self.player = CratePlayer(KEYS)
                self.turn(4, self.before)
                self.assertEqual(self.turn(8, board, receipt), WAIT)
                self.assertIsNone(self.player.layout)
                self.assertEqual(self.turn(12, self.before), WAIT)

    def test_preserves_known_target_under_destination(self):
        before = Board(8, frozenset({9,10,11,12,18,19,20}), frozenset({10}), frozenset({18,19}), 9)
        self.assertEqual(self.turn(4, before), ("press_key", {"key": "ArrowRight"}))
        self.turn(8, replace(before, player=10, goals=frozenset({9})), self.receipt())
        self.assertEqual(self.player.layout[2], frozenset({9,10}))

    def test_no_push_no_second_ungrounded_step_and_no_credit_after_lost_image(self):
        trapped = replace(self.before, floor=frozenset({8,9,10}), boxes=frozenset({9}))
        self.assertEqual(self.turn(4, trapped), WAIT)
        missing_two = replace(self.before, boxes=frozenset({16,17}))
        self.assertEqual(self.turn(8, missing_two), WAIT)
        self.assertEqual(self.turn(12, self.before), ("press_key", {"key": "ArrowRight"}))
        self.assertEqual(self.turn(16, None), WAIT)
        self.assertEqual(self.turn(20, self.before), WAIT)
        self.assertIsNone(self.player.layout)
