"""One tap when a newly arrived piece is still partly above the visible board."""
from io import BytesIO
from types import SimpleNamespace
import unittest

import numpy as np
from PIL import Image

from falling_blocks import BlockPlayer, SKIP
from growing_trail import Grid


class EarlyReveal(unittest.TestCase):
    def setUp(self):
        self.pile = {(0, 19), (1, 19), (0, 18), (1, 18)}
        self.entered = {(4, 0), (5, 0)}
        self.player = BlockPlayer(("ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"))
        self.player.stamp = .4
        self.player.grid = Grid(
            np.arange(7, 107, 10), np.arange(7, 207, 10), (0, 0, 103, 203),
            np.zeros(3), np.zeros(3), (204, 104),
        )
        self.player.pile = set()
        self.player.previous_cells = self.pile.copy()
        self.obs = SimpleNamespace(
            frame=12, elapsed_s=.6, program=[], held={"keys": [], "buttons": []},
            info={"grid_frames": 4, "fps": 20, "controls": "The down arrow moves it down faster."},
            last_action={"ok": True, "tool": "skip", "frame": 12, "run_frame": 9, "received_frame": 9},
        )

    def play(self, odd=None):
        # Give the calibrated reader exact centers, border and background.
        rgb = np.zeros((204, 104, 3), dtype=np.uint8)
        for x, y in self.pile | self.entered:
            rgb[y * 10 + 7, x * 10 + 7] = (250, 10, 10) if (x, y) == odd else (20, 160, 220)
        buf = BytesIO()
        Image.fromarray(rgb).save(buf, format="PNG")
        self.obs.image = buf.getvalue()
        return self.player.decide(self.obs)

    def test_reveal_once_then_wait_for_visible_shape(self):
        self.assertEqual(self.play(), ("press_key", {"key": "ArrowDown"}))
        self.assertEqual(self.player.pile, self.pile)
        self.obs.frame, self.obs.elapsed_s = 16, .8
        self.obs.last_action.update(frame=16, tool="press_key", run_frame=13, received_frame=13)
        self.assertEqual(self.play(), SKIP)

    def test_three_adjacent_cells_after_a_clear(self):
        self.player.pile = {(x, 19) for x in range(10)}
        self.entered.add((6, 0))
        self.obs.info["controls"] = "Down speeds its fall."
        self.obs.program = [{"keys": [], "buttons": []}]
        self.assertEqual(self.play(), ("press_key", {"key": "ArrowDown"}))

    def test_previous_picture_must_confirm_the_lower_board(self):
        self.player.previous_cells.remove((0, 19))
        self.assertEqual(self.play(), SKIP)

    def test_pile_did_not_change(self):
        self.player.pile = self.pile.copy()
        self.assertEqual(self.play(), SKIP)

    def test_impossible_pile_change(self):
        self.player.pile = {(0, 19)}
        self.assertEqual(self.play(), SKIP)

    def test_disconnected_strip(self):
        self.entered = {(4, 0), (6, 0)}
        self.assertEqual(self.play(), SKIP)

    def test_mixed_strip(self):
        self.assertEqual(self.play(odd=(5, 0)), SKIP)

    def test_tall_pile(self):
        self.pile = {(0, y) for y in range(7, 11)}
        self.player.previous_cells = self.pile.copy()
        self.assertEqual(self.play(), SKIP)

    def test_missing_or_misleading_controls(self):
        self.obs.info["controls"] = "Down drops to the bottom."
        self.assertEqual(self.play(), SKIP)

    def test_active_program(self):
        self.obs.program = [{"keys": ["ArrowLeft"], "buttons": []}]
        self.assertEqual(self.play(), SKIP)

    def test_pressed_key(self):
        self.obs.held["keys"] = ["ArrowDown"]
        self.assertEqual(self.play(), SKIP)

    def test_late_or_replaced_reply(self):
        self.obs.last_action["replaced"] = True
        self.assertEqual(self.play(), SKIP)

    def test_prior_press(self):
        self.obs.last_action["tool"] = "press_key"
        self.assertEqual(self.play(), SKIP)

    def test_gap_before_this_decision(self):
        self.player.stamp = .2
        self.assertEqual(self.play(), SKIP)

    def test_nested_court(self):
        self.player.on_nested_grid = True
        self.assertEqual(self.play(), SKIP)
