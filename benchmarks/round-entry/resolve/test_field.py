"""Check the complete opening, its receipt and the first clue-forced move."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import sys
import unittest

import numpy as np
from PIL import Image


WAIT = "skip", {}


def camera(frame, role="proof"):
    return packet("field", frame, role)


def gray(frame=16):
    with Image.open(BytesIO(camera(frame).image)) as picture:
        return np.asarray(picture.convert("L"), dtype=np.int16)


class BorderEvidence(unittest.TestCase):
    def launch(self, role="proof"):
        player = agent.Agent()
        self.assertEqual(step(player, camera(4, role)), ("press_key", {"key": "Enter"}))
        self.assertEqual(step(player, camera(8, role)), WAIT)
        self.assertEqual(step(player, camera(12, role)), WAIT)
        return player

    def opening(self):
        player = self.launch()
        action, point = step(player, camera(16))
        self.assertEqual(action, "click")
        receipt = camera(20)
        self.assertEqual(receipt.last_action["tool"], "click")
        self.assertTrue(receipt.last_action["ok"])
        self.assertEqual(point, {axis: receipt.program[0][axis] for axis in ("x", "y")})
        return player

    def test_trial_through_first_changed_action(self):
        player = self.launch("trial")
        obs = camera(16, "trial")
        self.assertEqual(obs.image, camera(16).image)
        self.assertEqual(step(player, obs), ("click", {"x": 251, "y": 83}))

    def test_control_reveal_and_only_forced_square(self):
        player = self.opening()
        for frame in (20, 24):
            self.assertEqual(step(player, camera(frame)), WAIT)
        obs = camera(28)
        self.assertEqual(step(player, obs), ("click", {"x": 327, "y": 159}))
        self.assertLessEqual(obs.elapsed_s - camera(4).elapsed_s, 2)
        field = player.unfamiliar.minefield
        self.assertEqual(field.board.count(COVERED), 74)
        self.assertEqual({i: n for i, n in enumerate(field.board) if n != COVERED},
                         {0: 0, 1: 1, 10: 0, 11: 1, 20: 1, 21: 2})
        self.assertEqual(forced_squares(field.board, field.grid.width), ({22}, set()))

    def test_pending_reveal_never_repeats_the_click(self):
        player = self.opening()
        self.assertEqual(step(player, camera(20)), WAIT)
        for frame in (24, 28, 32, 36):
            obs = camera(frame)
            obs.image = camera(16).image
            obs.frames = [(t, obs.image) for t, _ in obs.frames]
            self.assertEqual(step(player, obs), WAIT)
        self.assertEqual(player.unfamiliar.minefield.pending, 0)

    def test_rejected_or_stale_receipt(self):
        for fault in ({"ok": False}, {"frame": 16}, {"tool": "skip"}):
            player = self.opening()
            receipt = camera(20)
            receipt.last_action.update(fault)
            self.assertEqual(step(player, receipt), WAIT)
            for frame in (24, 28, 32):
                self.assertEqual(step(player, camera(frame)), WAIT)

    def test_stale_missing_or_held_observation(self):
        for fault in ("stale", "missing", "held"):
            obs = camera(16)
            if fault == "stale":
                obs.frames[-1] = (0, obs.image)
            elif fault == "missing":
                obs.frames.pop()
            else:
                obs.held["buttons"] = ["left"]
            self.assertEqual(step(self.launch(), obs), WAIT)

    def test_translated_rim_and_final_cell(self):
        for dx, dy in ((0, 0), (-80, -28), (5, 8)):
            grid = opening_grid(np.roll(gray(), (dy, dx), axis=(0, 1)))
            self.assertTrue(grid.separated)
            self.assertEqual((grid.width, len(grid.ys) - 1), (10, 8))
            self.assertEqual(grid.center(7, 9), {"x": 593 + dx, "y": 349 + dy})

    def test_alternate_pitches_and_gaps(self):
        for pitch, rows, cols, gap in ((24, 6, 7, 2), (31, 5, 8, 3), (42, 8, 6, 4)):
            frame = np.full((420, 510), 15, dtype=np.int16)
            x, y = 48, 40
            right, bottom = x + cols * pitch, y + rows * pitch
            frame[y-gap-5:bottom+gap+5, x-gap-5:right+gap+5] = 84
            frame[y-gap+1:bottom+gap-1, x-gap+1:right+gap-1] = 22
            tile = np.full((pitch, pitch), 22, dtype=np.int16)
            tile[1:-1, 1:-1] = 155
            tile[1:4, 1:-1] = 234
            tile[-4:-1, 1:-1] = 67
            frame[y:bottom, x:right] = np.tile(tile, (rows, cols))
            grid = opening_grid(frame)
            self.assertTrue(grid.separated)
            self.assertEqual(grid.xs, tuple(range(x, right + 1, pitch)))
            self.assertEqual(grid.ys, tuple(range(y, bottom + 1, pitch)))

    def test_clipped_edges_and_conflicting_rims(self):
        frame = gray()
        for crop in (frame[:, :610], frame[:, 234:], frame[:354], frame[66:]):
            self.assertIsNone(opening_grid(crop))
        for x in (229, 614):
            changed = frame.copy()
            changed[:, x] = 112
            self.assertIsNone(opening_grid(changed))
        for y in (61, 370):
            changed = frame.copy()
            changed[y] = 178
            self.assertIsNone(opening_grid(changed))

    def test_partial_reveal_and_damaged_faces(self):
        self.assertIsNone(opening_grid(gray(24)))
        frame = gray()
        for x, y in ((232, 64), (574, 64), (232, 330), (574, 330), (384, 178)):
            for damage in ("bevel", "center", "missing"):
                changed = frame.copy()
                if damage == "bevel":
                    changed[y+1:y+4, x+1:x+37] = frame[y+6, x+6]
                elif damage == "center":
                    changed[y+8:y+30, x+8:x+30] = 80
                else:
                    changed[y:y+38, x:x+38] = 16
                self.assertIsNone(opening_grid(changed), (x, y, damage))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "lab", "output"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    from minefield import COVERED, forced_squares, opening_grid
    from gga.protocol import Observation, tools, validate

    helpers = run_path(str(Path(__file__).resolve().parents[1] / "ground/test_board.py"),
                       init_globals=dict(args=args, agent=agent, Observation=Observation,
                                         tools=tools, validate=validate))
    packet, step = helpers["packet"], helpers["step"]
    result = unittest.main(argv=["field"], verbosity=2, exit=False).result
    passed = result.wasSuccessful() and result.testsRun == 9 and not result.skipped
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "minefield.py", "action_receipt.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=passed, successful=passed),
                         indent=2), file=stream)
    if not passed:
        sys.exit(1)
