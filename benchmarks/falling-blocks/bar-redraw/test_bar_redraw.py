"""A first sideways press can precede the picture of the restored pile."""
from io import BytesIO
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch

import numpy as np
from PIL import Image

from falling_blocks import BlockPlayer, SKIP
from growing_trail import Grid


LEFT, RIGHT, UP, DOWN = "ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"
ORANGE, CYAN = (240, 130, 25), (10, 210, 235)


class BarRedraw(TestCase):
    def packet(self, frame, cells, key, bar=(), color=CYAN):
        pixels = np.zeros((204, 104, 3), dtype=np.uint8)
        for x, y in cells:
            pixels[7 + 10 * y, 7 + 10 * x] = ORANGE
        for x, y in bar:
            pixels[7 + 10 * y, 7 + 10 * x] = color
        stream = BytesIO()
        Image.fromarray(pixels).save(stream, format="PNG")
        image = stream.getvalue()
        held = {"keys": [key] if key else [], "buttons": []}
        program = [dict(held, start_frame=frame, end_frame=frame + 2),
                   dict(keys=[], buttons=[], start_frame=frame + 2, end_frame=frame + 202)]
        return SimpleNamespace(
            frame=frame, elapsed_s=frame / 20, image=image, held=held, program=program,
            frames=[(t / 20, image) for t in range(frame - 3, frame + 1)],
            info={"grid_frames": 4, "fps": 20, "controls": "Down speeds its fall."},
            last_action={"ok": True, "tool": "press_key" if key else "skip", "frame": frame,
                         "run_frame": frame - 3, "received_frame": frame - 3},
        )

    def prepare(self, key=LEFT, row=18):
        self.player = BlockPlayer((LEFT, RIGHT, UP, DOWN))
        self.player.grid = Grid(
            np.arange(7, 107, 10), np.arange(7, 207, 10), (0, 0, 103, 203),
            np.zeros(3), np.zeros(3), (204, 104),
        )
        self.old = {(x, 19) for x in range(4)}
        square = {(x, y) for x in (8, 9) for y in (row, row + 1)}
        self.restored = self.old | square
        self.player.pile = self.old.copy()
        before = self.old | {(x, y - 1) for x, y in square}
        with patch("falling_blocks.placement", return_value=(0, 8)):
            self.assertEqual(self.player.decide(self.packet(8, before, None)),
                             ("press_key", {"key": DOWN}))
        self.landing = np.zeros((20, 10, 3), dtype=np.uint8)
        for x, y in self.restored:
            self.landing[y, x] = ORANGE
        self.reader = Mock(return_value=self.landing)
        self.player.grid.selected_centers = self.reader
        self.entry = self.packet(12, self.old, DOWN, {(x, 0) for x in range(3, 7)})
        self.entry.frames[:-1] = [(t / 20, b"landing") for t in range(9, 12)]
        self.lower = {(x, 1) for x in range(3, 7)}
        self.next = self.packet(16, self.restored, key, self.lower)

    def press(self, target=1):
        key = LEFT if target < 3 else RIGHT
        with patch("falling_blocks.placement", return_value=(0, target)):
            self.assertEqual(self.player.decide(self.entry), ("press_key", {"key": key}))
        self.assertEqual(self.player.pile, self.old)

    def test_pending_shift_counts_toward_the_same_target(self):
        for key, target in ((LEFT, 1), (RIGHT, 5)):
            with self.subTest(key=key):
                self.prepare(key)
                self.press(target)
                self.reader.assert_called_once_with(b"landing")
                with patch("falling_blocks.placement", return_value=(0, target)):
                    self.assertEqual(self.player.decide(self.next), ("press_key", {"key": key}))
                self.assertEqual(self.player.pile, self.restored)
                self.assertEqual(self.player.horizontal_run.issued, 2)

    def test_changed_or_adjacent_target_waits_for_the_pending_press(self):
        for first, revised in ((0, 3), (1, 5), (2, 2)):
            with self.subTest(first=first, revised=revised):
                self.prepare()
                self.press(first)
                with patch("falling_blocks.placement", return_value=(0, revised)):
                    self.assertEqual(self.player.decide(self.next), SKIP)
                self.assertEqual(self.player.pile, self.restored)

    def reject(self):
        self.press()
        self.assertEqual(self.player.decide(self.next), SKIP)
        self.assertEqual(self.player.pile, self.old)

    def test_both_receipts_clocks_and_release_programs_must_match(self):
        for stage in ("entry", "next"):
            for fault in ("refused", "dropped", "late", "clock", "held", "release", "buttons"):
                with self.subTest(stage=stage, fault=fault):
                    self.prepare()
                    packet = getattr(self, stage)
                    if fault == "late":
                        packet.last_action["received_frame"] = packet.frame + 1
                    elif fault == "clock":
                        packet.frames[0] = (0, packet.frames[0][1])
                    elif fault == "held":
                        packet.held["keys"] = [UP]
                    elif fault == "release":
                        packet.program.pop()
                    elif fault == "buttons":
                        packet.program[-1]["buttons"] = [1]
                    else:
                        packet.last_action[fault] = True
                    self.reject()

    def test_unsupported_or_wrong_landing(self):
        self.prepare(row=16)
        self.reject()
        for pixel in (None, (0, 19), (9, 19), (3, 4)):
            with self.subTest(pixel=pixel):
                self.prepare()
                if pixel is None:
                    self.reader.return_value = None
                else:
                    x, y = pixel
                    self.landing[y, x] = CYAN
                self.reject()

    def test_wrong_pile_bar_or_unsteady_second_packet(self):
        for fault in ("pile", "color", "column", "row", "unsteady"):
            with self.subTest(fault=fault):
                self.prepare()
                if fault == "pile":
                    other = self.restored - {(8, 18)} | {(7, 19)}
                    self.next = self.packet(16, other, LEFT, self.lower)
                elif fault == "color":
                    self.next = self.packet(16, self.restored, LEFT, self.lower, ORANGE)
                elif fault == "unsteady":
                    self.next.frames[0] = (13 / 20, self.entry.image)
                else:
                    dx, dy = (1, 0) if fault == "column" else (0, 1)
                    shifted = {(x + dx, y + dy) for x, y in self.lower}
                    self.next = self.packet(16, self.restored, LEFT, shifted)
                self.reject()

    def test_missing_packet_expires_the_landing(self):
        self.prepare()
        self.press()
        self.next.image = None
        self.assertEqual(self.player.decide(self.next), SKIP)
        late = self.packet(20, self.restored, LEFT, self.lower)
        self.assertEqual(self.player.decide(late), SKIP)
        self.assertEqual(self.player.pile, self.old)
