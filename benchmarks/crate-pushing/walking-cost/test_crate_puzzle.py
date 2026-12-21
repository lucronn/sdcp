from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from crate_puzzle import Board, CratePlayer, PushSearch, crate_rule, shorter_walks


class CratePuzzleTest(TestCase):
    def setUp(self):
        self.board = Board(
            7, frozenset(range(8, 13)), frozenset({12}), frozenset({10}), 8
        )
        self.keys = ("right", "down", "left", "up")

    def test_push_search_checks_support_and_irreversible_corners(self):
        self.assertEqual(PushSearch(self.board).advance(), [(10, 1), (11, 1)])
        trapped = Board(7, self.board.floor, frozenset({12}), frozenset({8}), 9)
        solver = PushSearch(trapped)
        self.assertIsNone(solver.advance())
        self.assertFalse(solver.pending)

    def test_readback_before_consuming_a_push(self):
        p = CratePlayer(self.keys)

        def step(frame, board, receipt):
            obs = SimpleNamespace(
                image=bytes([frame]), frame=frame, last_action=receipt
            )
            with patch("crate_puzzle.read_board", return_value=(board, None)):
                return p.decide(obs)

        def ack(frame):
            return dict(
                tool="press_key",
                ok=True,
                run_frame=frame - 3,
                received_frame=frame - 3,
                frame=frame,
            )

        def moved(box, person):
            return Board(
                7, self.board.floor, self.board.goals, frozenset({box}), person
            )

        right = ("press_key", {"key": "right"})
        self.assertEqual(step(4, self.board, {}), right)
        self.assertEqual(step(8, moved(10, 9), ack(8)), right)
        self.assertEqual(step(12, moved(10, 9), ack(12)), right)
        self.assertEqual(p.route[0], (10, 1))
        self.assertEqual(step(16, moved(11, 10), ack(16)), right)
        self.assertEqual(p.route[0], (11, 1))
        self.assertEqual(step(20, moved(12, 11), ack(20)), ("skip", {}))

    def test_requires_a_push_goal_and_documented_movement(self):
        self.assertTrue(
            crate_rule("Arrow keys to walk", "Push the boxes onto their goals.")
        )
        self.assertFalse(
            crate_rule("Arrow keys to move", "Collect boxes on the way to the goal.")
        )
        self.assertFalse(
            crate_rule("Click the target", "Push the boxes onto the goals.")
        )

    def test_shorter_walk_preserves_both_crates_paths(self):
        room = frozenset(y * 10 + x for y in range(1, 5) for x in range(1, 9))
        board = Board(10, room, frozenset({23, 37}), frozenset({22, 36}), 35)
        near_first = [(36, 1), (22, 1)]
        self.assertEqual(shorter_walks(board, list(reversed(near_first))), near_first)
        self.assertEqual(shorter_walks(board, near_first), near_first)
        incomplete = [(36, 1), (37, -1)]
        self.assertIs(shorter_walks(board, incomplete), incomplete)

    def test_crate_blocking_the_push_destination_has_to_move_first(self):
        room = frozenset(y * 10 + x for y in range(1, 5) for x in range(1, 9))
        board = Board(10, room, frozenset({23, 33}), frozenset({22, 23}), 13)
        route = [(23, 10), (22, 1)]
        self.assertEqual(shorter_walks(board, route), route)
