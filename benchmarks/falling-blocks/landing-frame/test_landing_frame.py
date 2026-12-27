"""Recover a pictured landing for one decision without guessing the next shape."""
from io import BytesIO
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock

import numpy as np
from PIL import Image

from falling_blocks import BlockPlayer, Descent, Rotation, SKIP
from growing_trail import Grid


DOWN = "ArrowDown"
TAP = "press_key", {"key": DOWN}


class LandingFrame(TestCase):
    def setUp(self):
        self.grid = Grid(
            np.arange(7, 107, 10), np.arange(7, 207, 10), (0, 0, 103, 203),
            np.zeros(3), np.zeros(3), (204, 104),
        )
        self.pile = {(x, 19) for x in range(4)}
        self.square = {(x, y) for x in (8, 9) for y in (18, 19)}
        self.strip = {(3, 0), (4, 0), (5, 0)}
        self.prepare()

    def prepare(self):
        self.player = BlockPlayer(("ArrowLeft", "ArrowRight", "ArrowUp", DOWN))
        self.player.stamp = .4
        self.player.grid = self.grid
        self.player.pile = self.pile
        self.player.previous_cells = self.pile | {(x, y - 1) for x, y in self.square}
        position = Rotation(8, ((0, 0), (0, 1), (1, 0), (1, 1)), 8, 17, frozenset(self.pile))
        self.player.descent = Descent(position, "press_key", True)
        self.landing = self.colors(self.pile | self.square)
        self.grid.selected_centers = Mock(return_value=self.landing)
        self.hidden = self.picture(12, self.pile, "press_key", [DOWN])

    @staticmethod
    def colors(cells):
        pixels = np.zeros((20, 10, 3), dtype=np.uint8)
        for x, y in cells:
            pixels[y, x] = 240, 130, 25
        return pixels

    def picture(self, frame, cells, tool="skip", keys=None):
        im = Image.new("RGB", (104, 204))
        for x, y in cells:
            im.putpixel((self.grid.xs[x], self.grid.ys[y]), (240, 130, 25))
        stream = BytesIO()
        im.save(stream, format="PNG")
        image = stream.getvalue()
        held = {"keys": keys or [], "buttons": []}
        return SimpleNamespace(
            frame=frame, elapsed_s=frame / 20, image=image, held=held, program=[held.copy()],
            frames=[((frame - n) / 20, b"landing" if n else image) for n in (3, 2, 1, 0)],
            info={"grid_frames": 4, "fps": 20, "controls": "Down speeds its fall."},
            last_action={"ok": True, "tool": tool, "frame": frame,
                         "run_frame": frame - 3, "received_frame": frame - 3},
        )

    def blank(self):
        self.assertEqual(self.player.decide(self.hidden), SKIP)
        return self.player.redraw_pile

    def test_first_partial_entry_then_no_repeat(self):
        expected = self.pile | self.square
        self.assertEqual(self.blank(), expected)
        self.grid.selected_centers.assert_called_once_with(b"landing")
        self.assertEqual(self.player.decide(self.picture(16, expected | self.strip)), TAP)
        self.assertIsNone(self.player.redraw_pile)
        self.assertEqual(self.player.decide(self.picture(20, expected | self.strip)), SKIP)

    def test_one_and_two_cleared_rows(self):
        for lines in (1, 2):
            with self.subTest(lines=lines):
                self.pile = {(0, 17)} | {(x, 19 - row) for x in range(8) for row in range(lines)}
                self.prepare()
                expected = {(0, 17 + lines)}
                if lines == 1:
                    expected |= {(8, 19), (9, 19)}
                self.assertEqual(self.blank(), expected)
                self.assertEqual(self.player.decide(self.picture(16, expected | self.strip)), TAP)

    def test_changed_pile_cannot_confirm(self):
        expected = self.blank()
        changed = (expected - {(8, 19)}) | {(5, 19)}
        self.assertEqual(self.player.decide(self.picture(16, changed | self.strip)), SKIP)
        self.assertIsNone(self.player.redraw_pile)

    def test_invalid_packet_or_receipt(self):
        for field in ("dropped", "error", "refused", "replaced"):
            with self.subTest(field=field):
                self.prepare()
                self.hidden.last_action[field] = True
                self.assertIsNone(self.blank())
                self.grid.selected_centers.assert_not_called()
        self.prepare()
        self.hidden.frames[1] = (.15, b"stale")
        self.assertIsNone(self.blank())
        self.grid.selected_centers.assert_not_called()

    def test_unsupported_drop_or_stale_press(self):
        for row, stamp in ((16, 8), (17, 4)):
            self.prepare()
            last = self.player.descent.last
            position = Rotation(stamp, last.shape, 8, row, last.pile)
            self.player.descent = Descent(position, "press_key", True)
            self.assertIsNone(self.blank())
            self.grid.selected_centers.assert_not_called()

    def test_unreadable_mismatched_or_recolored(self):
        for pixel in (None, (0, 0), (0, 19), (9, 18)):
            with self.subTest(pixel=pixel):
                self.prepare()
                if pixel is None:
                    self.grid.selected_centers.return_value = None
                else:
                    x, y = pixel
                    self.landing[y, x] = 40, 180, 240
                self.assertIsNone(self.blank())

    def test_repeated_or_missing_observation_consumes_the_evidence(self):
        for missing in (False, True):
            self.prepare()
            expected = self.blank()
            repeat = self.picture(16, self.pile)
            if missing:
                repeat.image = None
            self.assertEqual(self.player.decide(repeat), SKIP)
            self.assertIsNone(self.player.redraw_pile)
            self.assertEqual(self.player.decide(self.picture(20, expected | self.strip)), SKIP)

    def test_wait_must_be_delivered_and_controls_idle(self):
        for bad in ("held", "program", "notice", "refused", "clock"):
            with self.subTest(bad=bad):
                self.prepare()
                next_obs = self.picture(16, self.blank() | self.strip)
                if bad == "held":
                    next_obs.held["keys"] = [DOWN]
                elif bad == "program":
                    next_obs.program[0]["keys"] = [DOWN]
                elif bad == "clock":
                    next_obs.frames.pop()
                else:
                    next_obs.last_action[bad] = "late"
                self.assertEqual(self.player.decide(next_obs), SKIP)
                self.assertIsNone(self.player.redraw_pile)
