"""Counterexamples for a downward tap that was seen on the board."""

import unittest
from types import SimpleNamespace

from falling_blocks import SingleDescent


class DescentTests(unittest.TestCase):
    def setUp(self):
        self.old = frozenset({(2, 1), (3, 1), (2, 2), (3, 2)})
        self.piece = {(x, y + 1) for x, y in self.old}
        self.pile = frozenset({(6, 16)})
        self.last = SingleDescent(56, self.old, self.pile)
        self.obs = SimpleNamespace(
            frame=60,
            held={"keys": ["ArrowDown"], "buttons": []},
            info={"grid_frames": 4, "controls": "The down arrow moves it down faster."},
            last_action={"frame": 60, "tool": "press_key", "run_frame": 57,
                         "received_frame": 57, "ok": True},
        )

    def ready(self):
        return self.last.ready_for_two(self.obs, self.piece, self.pile, 20, "ArrowDown")

    def test_released_or_only_own_key_is_held(self):
        self.assertTrue(self.ready())
        self.obs.held["keys"] = []
        self.assertTrue(self.ready())
        for keys in (["ArrowLeft"], ["ArrowDown", "ArrowRight"]):
            self.obs.held["keys"] = keys
            self.assertFalse(self.ready())
        self.obs.held = {"keys": [], "buttons": [0]}
        self.assertFalse(self.ready())

    def test_four_rows_of_room_are_insufficient(self):
        self.pile |= {(3, 8)}
        self.last = SingleDescent(56, self.old, self.pile)
        self.assertFalse(self.ready())

    def test_slide_or_stale_receipt_is_insufficient(self):
        self.piece = {(x + 1, y + 1) for x, y in self.old}
        self.assertFalse(self.ready())
        self.piece = {(x, y + 2) for x, y in self.old}
        self.assertTrue(self.ready())
        self.obs.last_action["run_frame"] = 55
        self.assertFalse(self.ready())
