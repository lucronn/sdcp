"""Check covered-board recovery and the first supported click on recorded observations."""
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


def gray(number=16, role="trial"):
    with Image.open(BytesIO(packet("field", number, role).image)) as picture:
        return np.asarray(picture.convert("L"), dtype=np.int16)


def turns(role):
    path = args.lab / "pairs" / ("field-" + role) / "turns.jsonl"
    for row in path.read_bytes().splitlines():
        yield json.loads(row)


class GridEvidence(unittest.TestCase):
    def opening(self):
        player = agent.Agent()
        for number, expected in ((4, ("press_key", {"key": "Enter"})), (8, WAIT), (12, WAIT)):
            self.assertEqual(step(player, packet("field", number, "trial")), expected)
        return player

    def test_first_supported_click(self):
        trial = list(turns("trial"))[:4]
        self.assertEqual([row["frame"] for row in trial], [4, 8, 12, 16])
        for row in trial:
            image = packet("field", row["frame"], "trial").image
            self.assertEqual(sha256(image).hexdigest(), row["image_sha256"])
        obs = packet("field", 16, "trial")
        tool, point = step(self.opening(), obs)
        self.assertEqual((tool, point), ("click", {"x": 41, "y": 73}))
        control = next(row for row in turns("proof") if row["tool"] == "click")
        self.assertEqual(control["image_sha256"], trial[-1]["image_sha256"])
        for axis in ("x", "y"):
            self.assertLessEqual(abs(point[axis] - control["params"][axis]), 2)

    def test_translated_header_and_side_panel(self):
        for dx, dy in ((0, 0), (85, 4)):
            frame = np.roll(gray(), (dy, dx), axis=(0, 1))
            self.assertTrue(fences(frame, 1))
            self.assertFalse(fences(frame, 0))
            grid = opening_grid(frame)
            self.assertEqual((grid.width, len(grid.ys)-1), (11, 10))
            self.assertEqual(grid.center(0, 0), {"x": 41 + dx, "y": 73 + dy})
            self.assertEqual(opening_grid(frame.T), Grid(grid.ys, grid.xs))

    def test_mixed_faces_with_intact_bevels(self):
        # Cropping the wide header to board width makes both axes directly visible.
        frame = gray()
        direct = opening_grid(frame[:, :392])
        self.assertIsNotNone(direct)
        for row, col in ((0, 0), (4, 6), (9, 10)):
            mixed = frame.copy()
            x, y = 41 + 32*col, 73 + 32*row
            mixed[y-8:y+8, x-8:x+8] = 25
            self.assertEqual(opening_grid(mixed[:, :392]), direct)
            self.assertIsNone(opening_grid(mixed))
            self.assertIsNone(opening_grid(mixed.T))

    def test_separated_grid_checks_projected_corner(self):
        frame = np.full((240, 360), 20, dtype=np.int16)
        frame[8:15, :] = 220
        tile = np.full((24, 24), 20, dtype=np.int16)
        tile[1:-1, 1:-1] = 154
        tile[1, 1:-1] = tile[1:-1, 1] = 235
        tile[-2, 1:-1] = tile[1:-1, -2] = 50
        frame[28:196, 30:174] = np.tile(tile, (7, 6))
        self.assertFalse(fences(frame, 0))
        grid = opening_grid(frame)
        self.assertTrue(grid.separated)
        self.assertEqual(grid.center(6, 5), {"x": 162, "y": 184})
        frame[178:190, 156:168] = 75
        self.assertTrue(all(raised(t, True) for t in grid.tiles(frame)))
        self.assertIsNone(opening_grid(frame))
        self.assertIsNone(opening_grid(frame.T))

    def test_missing_or_revealed_board(self):
        self.assertIsNone(opening_grid(gray(4)))
        self.assertIsNone(opening_grid(gray(28, "proof")))
        self.assertIsNone(opening_grid(np.zeros_like(gray())))

    def test_reject_unconfirmed_second_view(self):
        for fault in ("held", "stale", "missing", "mixed"):
            with self.subTest(fault=fault):
                obs = packet("field", 16, "trial")
                if fault == "held":
                    obs.held["buttons"] = ["left"]
                elif fault == "stale":
                    obs.frames[-1] = (0, obs.image)
                elif fault == "missing":
                    obs.frames.pop(0)
                else:
                    data = BytesIO()
                    with Image.open(BytesIO(obs.image)) as picture:
                        picture.paste((20, 20, 20), (33, 65, 49, 81))
                        picture.save(data, format="JPEG", quality=95)
                    obs.image = data.getvalue()
                    obs.frames = [(time, obs.image) for time, _ in obs.frames]
                self.assertEqual(step(self.opening(), obs), WAIT)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "lab", "output"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    from gga.protocol import Observation, tools, validate
    import agent
    from minefield import Grid, fences, opening_grid, raised

    helper = Path(__file__).resolve().parents[1] / "ground/test_board.py"
    replay = run_path(str(helper), init_globals=dict(args=args, Observation=Observation,
                                                    tools=tools, validate=validate))
    packet, step, WAIT = replay["packet"], replay["step"], replay["WAIT"]
    result = unittest.main(argv=["grid"], verbosity=2, exit=False).result
    successful = result.wasSuccessful() and result.testsRun == 6 and not result.skipped
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "minefield.py", "action_receipt.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, successful=successful),
                         indent=2), file=stream)
    if not successful:
        sys.exit(1)
