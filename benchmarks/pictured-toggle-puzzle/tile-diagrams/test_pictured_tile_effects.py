import unittest
from types import SimpleNamespace

import numpy as np
from PIL import Image, ImageDraw

from tile_toggle import TogglePuzzle, _pictured_offsets


def draw_tile(ink, x, y, offsets, pitch=6):
    for dx, dy in offsets:
        left = x + dx * pitch - pitch // 2
        top = y + dy * pitch - pitch // 2
        ink.rectangle((left, top, left + pitch, top + pitch), outline=150,
                      fill=150 if (dx, dy) == (0, 0) else None)


def board(state):
    image = Image.new("L", (248, 248), 173)
    draw = ImageDraw.Draw(image)
    for cell in range(25):
        x, y = 4 + 48 * (cell % 5), 4 + 48 * (cell // 5)
        draw.rectangle((x, y, x + 48, y + 48), fill=252 if state & (1 << cell) else 70)
        neighbors = [(0, 0)] + ([(1, 0)] if cell % 5 < 4 else [])
        draw_tile(draw, x + 24, y + 24, neighbors)
    for i in range(6):
        p = 4 + 48 * i
        draw.line((p, 4, p, 244), fill=150)
        draw.line((4, p, 244, p), fill=150)
    return image


class PicturedEffects(unittest.TestCase):
    def test_light_and_dark_cells_and_two_different_pitches(self):
        shape = [(0, 0), (-1, -1), (0, -1), (-1, 0), (1, 1)]
        for bg in (70, 252):
            for pitch in (4, 6, 8):
                tile = Image.new("L", (48, 48), bg)
                draw_tile(ImageDraw.Draw(tile), 24, 24, shape, pitch)
                read = _pictured_offsets(np.array(tile, dtype=np.int16), bg)
                self.assertEqual(set(read), set(shape))

    def test_missing_stroke_and_cursor_ink_abstain(self):
        tile = Image.new("L", (48, 48), 252)
        draw = ImageDraw.Draw(tile)
        draw_tile(draw, 24, 24, [(0, 0), (1, 0)])
        for x, y, color in ((33, 24, 252), (29, 24, 30), (24, 24, 252)):
            damaged = tile.copy()
            damaged.putpixel((x, y), color)
            self.assertIsNone(_pictured_offsets(np.array(damaged, dtype=np.int16), 252))

    def test_no_calibration_from_refused_click_and_rejection_on_contradiction(self):
        policy = TogglePuzzle(True)
        state = 0x0101555
        frame = 0

        def see(receipt=None):
            nonlocal frame
            frame += 4
            last = {**(receipt or {"tool": "skip", "ok": True}), "frame": frame}
            obs = SimpleNamespace(info={"width": 248, "height": 248}, last_action=last,
                                  frame=frame, elapsed_s=frame / 20)
            return policy.decide(board(state), obs)[0]

        def next_click():
            for _ in range(6):
                if see() == "click":
                    return policy.pending[1]
            self.fail("No puzzle click requested")

        next_click()
        self.assertEqual(see({"tool": "click", "ok": False}), "skip")
        self.assertFalse(policy.diagram_examples)
        for i in range(2):
            cell = next_click() if policy.pending is None else policy.pending[1]
            self.assertFalse(policy.forecast["calibrated"])
            state ^= (1 << cell) | (1 << (cell + 1) if cell % 5 < 4 else 0)
            see({"tool": "click", "ok": True})
            self.assertEqual(see(), "click")
            self.assertEqual(len(policy.diagram_examples), i + 1)
        self.assertTrue(policy.forecast["calibrated"])
        _, cell, _, _ = policy.pending
        other = cell + 5 if cell < 20 else cell - 5
        actual = (1 << cell) | (1 << other)
        state ^= actual
        see({"tool": "click", "ok": True})
        see()
        self.assertTrue(policy.rejected_diagrams)
        self.assertEqual(policy.effects[cell], actual)
        self.assertIsNone(policy.pending_diagram)
