"""The flagging phase waits for both game receipts and visible mode changes."""

import unittest
from types import SimpleNamespace

import minefield as field


class FinishGuards(unittest.TestCase):
    def setUp(self):
        self.player = field.Minefield()
        self.board = (2, field.COVERED, 2, field.COVERED)
        self.player.grid = field.Grid((0, 24, 48), (0, 24, 48))
        self.player.mark_board = self.board
        self.player.flags = frozenset()
        self.player.mark_anchor = (10, 60)
        self.player.button = (False, 10, 60)

    def mark(self):
        return self.player.mark(self.board, 100)

    def test_unselected_mode_never_sends_a_square_click(self):
        self.assertEqual(self.mark(), ("click", {"x": 10, "y": 60}))
        self.assertEqual(self.mark(), ("skip", {}))
        self.player.button = None
        self.assertEqual(self.mark(), ("skip", {}))
        self.player.button = (True, 11, 60)
        self.assertEqual(self.mark(), ("skip", {}))

    def test_expected_marker_required_before_next_mark(self):
        self.mark()
        self.player.button = (True, 10, 60)
        self.assertEqual(self.mark(), ("click", {"x": 36, "y": 12}))
        self.player.button = (False, 10, 60)
        self.assertEqual(self.mark(), ("skip", {}))
        self.player.flags = frozenset({3})
        self.assertEqual(self.mark(), ("skip", {}))
        self.player.flags = frozenset({1})
        self.assertEqual(self.mark(), ("click", {"x": 10, "y": 60}))
        self.player.button = (True, 10, 60)
        self.assertEqual(self.mark(), ("click", {"x": 36, "y": 36}))
        self.player.flags = frozenset({1, 3})
        self.assertEqual(self.mark(), ("skip", {}))

    def test_changed_board_missing_or_rejected_receipt_prevents_a_mark(self):
        self.mark()
        self.assertEqual(self.player.mark(tuple(reversed(self.board)), 104), ("skip", {}))
        for receipt in ({}, {"tool": "click", "ok": True, "run_frame": 98},
                        {"tool": "click", "ok": False, "run_frame": 101}):
            packet = SimpleNamespace(frame=104, image=b"unused", last_action=receipt)
            self.assertEqual(self.player.decide(packet, None), ("skip", {}))
        self.assertTrue(self.player.mark_failed)
        self.player.button = (True, 10, 60)
        self.assertEqual(self.mark(), ("skip", {}))
