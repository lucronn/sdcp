"""Regression cases for missed top-row entries and acknowledged descent."""
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock

import numpy as np

from falling_blocks import descend, missed_entry


class Entrance(TestCase):
    def setUp(self):
        self.pile = {(0, 11), (1, 11)}
        self.fixed = {(x, y) for x in (0, 1) for y in (9, 10)}
        self.new = {(x, 1) for x in range(3, 7)}
        self.now = np.zeros((12, 8, 3), dtype=np.uint8)
        for x, y in self.pile | self.fixed:
            self.now[y, x] = 210, 215, 15
        self.now[1, 3:7] = 10, 190, 210
        self.earlier = self.now.copy()
        self.earlier[0], self.earlier[1] = self.now[1], self.now[0]
        self.read = Mock(return_value=self.earlier)
        self.grid = SimpleNamespace(ys=range(12), background=np.zeros(3), selected_centers=self.read)
        self.obs = SimpleNamespace(
            info={"fps": 20, "grid_frames": 4}, frame=12, image=b"now", elapsed_s=.6,
            frames=[(.45, b"old"), (.50, b"entry"), (.55, b"now"), (.60, b"now")],
        )

    def result(self):
        return missed_entry(self.obs, self.grid, self.now, self.pile | self.fixed,
                            self.pile, self.new | self.fixed)

    def test_latest_distinct_sample_only(self):
        self.assertEqual(self.result(), self.pile | self.fixed)
        self.read.assert_called_once_with(b"entry")

    def test_changed_pile_or_differently_colored_entry(self):
        self.earlier[11, 0] = 0
        self.assertIsNone(self.result())
        self.earlier[11, 0] = self.now[11, 0]
        self.earlier[0, 4] = 190, 20, 10
        self.assertIsNone(self.result())

    def test_missing_evidence(self):
        self.read.return_value = None
        self.assertIsNone(self.result())
        self.read.return_value = self.earlier
        self.obs.frames[0] = (0.25, b"old")
        self.assertIsNone(self.result())
        self.obs.frames = self.obs.frames[1:]
        self.assertIsNone(self.result())
        self.read.assert_called_once()

    def test_unsupported_or_mixed_landing(self):
        self.now[9, 0] = 140, 25, 14
        self.assertIsNone(self.result())
        self.now[9, 0] = self.now[9, 1]
        self.pile = set()
        self.earlier[11] = 0
        self.assertIsNone(self.result())
        self.read.assert_not_called()

    def test_wrong_direction_or_shape(self):
        self.earlier[0] = 0
        self.earlier[2] = self.now[1]
        self.assertIsNone(self.result())
        self.earlier[2] = 0
        self.earlier[0] = np.roll(self.now[1], 1, axis=0)
        self.assertIsNone(self.result())


class FastDrop(TestCase):
    def setUp(self):
        self.held = {"keys": ["ArrowDown"], "buttons": []}
        self.info = {"grid_frames": 4, "controls": "The down arrow moves it down faster."}
        self.pile = set()

    def step(self, frame, row, prior=None, height=20, tool="press_key", **changes):
        receipt = dict(frame=frame, tool=tool, ok=True, run_frame=frame-3, received_frame=frame-2)
        receipt.update(changes)
        obs = SimpleNamespace(frame=frame, info=self.info, held=self.held, last_action=receipt)
        return descend(obs, {(x, row) for x in range(4)}, self.pile, height, "ArrowDown", prior)

    def start(self):
        first, one = self.step(4, 2)
        second, two = self.step(8, 3, one)
        self.assertEqual(first, ("press_key", {"key": "ArrowDown"}))
        self.assertEqual(first, second)
        return two

    def test_verified_pair_can_continue_with_a_sequence_receipt(self):
        action, pair = self.step(12, 4, self.start())
        self.assertEqual(action[0], "sequence")
        self.assertEqual([s["keys"] for s in action[1]["steps"]],
                         [[], ["ArrowDown"], [], ["ArrowDown"], []])
        self.held["keys"] = []
        action, _ = self.step(16, 6, pair, tool="sequence")
        self.assertEqual(action[0], "sequence")
        self.assertEqual(sum(s["duration_frames"] for s in action[1]["steps"]), 3)
        self.assertEqual(self.step(16, 6, pair)[0][0], "press_key")

    def test_conflict_or_unsupported_control(self):
        two = self.start()
        for change in ({"ok": False}, {"dropped": 1}, {"replaced": 1}, {"received_frame": 13}):
            self.assertEqual(self.step(12, 4, two, **change)[0][0], "press_key")
        self.held["keys"] = ["ArrowUp"]
        self.assertEqual(self.step(12, 4, two)[1], None)
        self.held["keys"] = []
        self.info["controls"] = "Down drops to bottom."
        self.assertEqual(self.step(12, 4, two)[1], None)

    def test_no_motion_late_or_obstructed(self):
        two = self.start()
        for frame, row, height in ((12, 3, 20), (16, 4, 20), (12, 4, 10), (12, 7, 20)):
            self.assertEqual(self.step(frame, row, two, height)[0][0], "press_key")
        self.pile = {(2, 9)}
        self.assertEqual(self.step(12, 4, self.start())[0][0], "press_key")
