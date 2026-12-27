"""Check the exact board left by a clear and the entry that follows it."""
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock

import numpy as np

from falling_blocks import cleared_entry


class ClearedEntry(TestCase):
    def setUp(self):
        self.pile = {(x, 11) for x in range(8) if x != 3} | {(0, 10)}
        self.landing = {(3, 9), (3, 10), (3, 11), (4, 10)}
        self.settled = {(0, 11), (3, 10), (3, 11), (4, 11)}
        self.bar = {(x, 1) for x in range(2, 6)}
        self.read = Mock()
        self.grid = SimpleNamespace(xs=range(8), ys=range(12), background=np.zeros(3),
                                    selected_centers=self.read)
        self.obs = SimpleNamespace(
            info={"fps": 20, "grid_frames": 4}, frame=12, elapsed_s=0.6, image=b"now",
            last_action=dict(frame=12, tool="press_key", ok=True, run_frame=9, received_frame=9),
            frames=[(.45, b"entry"), (.50, b"entry"), (.55, b"entry"), (.60, b"now")],
        )
        self.paint()

    def paint(self):
        self.now = np.zeros((12, 8, 3), dtype=np.uint8)
        for x, y in self.settled:
            self.now[y, x] = 240, 130, 25
        self.earlier = self.now.copy()
        for x, y in self.bar:
            self.now[y, x] = self.earlier[0, x] = 30, 210, 200
        self.read.return_value = self.earlier

    def result(self, last=.4):
        return cleared_entry(self.obs, self.grid, self.now, self.pile | self.landing,
                             self.pile, self.settled | self.bar, last)

    def test_shifted_pile_and_full_bar(self):
        self.assertEqual(self.result(), self.settled)
        self.read.assert_called_once_with(b"entry")

    def test_two_rows_and_empty_result(self):
        self.pile = {(x, y) for y in (10, 11) for x in range(2, 8)}
        self.landing = {(x, y) for y in (10, 11) for x in range(2)}
        self.settled = set()
        self.bar = {(x, 2) for x in range(2, 6)}
        self.paint()
        self.assertEqual(self.result(), set())

    def test_wrong_shift_even_with_matching_pictures(self):
        self.settled.remove((0, 11))
        self.settled.add((1, 11))
        self.paint()
        self.assertIsNone(self.result())
        self.read.assert_not_called()

    def test_broken_landing_and_support(self):
        self.landing.remove((4, 10))
        self.landing.add((7, 10))
        self.assertIsNone(self.result())
        self.landing = {(3, y) for y in range(5, 9)}
        self.assertIsNone(self.result())
        self.read.assert_not_called()

    def test_failed_read_or_changed_colors(self):
        self.read.return_value = None
        self.assertIsNone(self.result())
        self.paint()
        self.earlier[11, 3] = 210, 55, 5
        self.assertIsNone(self.result())
        self.paint()
        self.earlier[0, 3] = 195, 50, 75
        self.assertIsNone(self.result())

    def test_no_visible_top_entry(self):
        self.earlier[0] = self.earlier[0, 0]
        self.assertIsNone(self.result())
        self.obs.frames = [(t, b"now") for t, _ in self.obs.frames]
        self.assertIsNone(self.result())
        self.assertEqual(self.read.call_count, 1)

    def test_discontinuous_clock_and_failed_delivery(self):
        self.assertIsNone(self.result(last=.2))
        self.obs.frames[0] = (.35, b"entry")
        self.assertIsNone(self.result())
        self.obs.frames[0] = (.45, b"entry")
        for key in ("refused", "replaced", "error", "dropped"):
            with self.subTest(key=key):
                self.obs.last_action[key] = True
                self.assertIsNone(self.result())
                del self.obs.last_action[key]
        self.read.assert_not_called()
