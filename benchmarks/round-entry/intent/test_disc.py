"""Verify hollow hints and legal continuations with recorded SDK observations."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import sys
import unittest

from PIL import Image


WAIT = "skip", {}
OPENING = (19, 26, 37, 44)
REPLY = (17, 26, 37, 44)


def camera(frame, role="proof"):
    return packet("discs", frame, role)


def picture(frame=12, width=640):
    return agent.game_thumbnail(camera(frame).image, width)


def center(index):
    # Measured on the native 640 x 400 camera image.
    row, column = divmod(index, 8)
    return 312 + 40 * column, 76 + 40 * row


def tile(image, index):
    x, y = center(index)
    return image.crop((x - 18, y - 18, x + 18, y + 18))


def paint(image, index, patch):
    x, y = center(index)
    image.paste(patch, (x - 18, y - 18))


def edited(image):
    stream = BytesIO()
    image.save(stream, "JPEG", quality=95)
    obs = camera(12)
    obs.image = stream.getvalue()
    obs.frames = [(t, obs.image) for t, _ in obs.frames]
    return obs


class HollowMoves(unittest.TestCase):
    def launch(self, role="proof"):
        player = agent.Agent()
        self.assertEqual(step(player, camera(4, role)), ("press_key", {"key": "Space"}))
        self.assertEqual(step(player, camera(8, role)), WAIT)
        return player

    def test_recorded_marks_and_last_move_dot(self):
        opening = OTHER_DIAGONAL, DIAGONAL
        placed = place(*opening, 1 << 19)
        reply = place(*placed[::-1], 1 << 18)[::-1]
        for width in (480, 512, 640):
            for frame, expected in ((12, opening), (24, placed), (36, reply)):
                with self.subTest(width=width, frame=frame):
                    reading = read_board(picture(frame, width))
                    self.assertIsNotNone(reading)
                    self.assertEqual(reading[0], expected)

    def test_launch_through_first_changed_action(self):
        for role in ("trial", "ranked", "proof"):
            player = self.launch(role)
            active = camera(12, role)
            self.assertEqual(active.image, camera(12).image)
            action, point = step(player, active)
            self.assertEqual(action, "click")
            control = camera(20).program[0]
            for key in ("x", "y"):
                self.assertAlmostEqual(point[key], control[key], delta=2)

    def test_control_placement_and_opponent_reply(self):
        # Sample the settled opening at the control's decision frame.
        player = self.launch()
        action, point = step(player, camera(16))
        self.assertEqual(action, "click")
        receipt = camera(20)
        self.assertEqual(receipt.last_action["tool"], "click")
        self.assertTrue(receipt.last_action["ok"])
        for key in ("x", "y"):
            self.assertAlmostEqual(point[key], receipt.program[0][key], delta=2)
        for frame in range(20, 36, 4):
            self.assertEqual(step(player, camera(frame)), WAIT)
        action, target = step(player, camera(36))
        self.assertEqual(action, "click")
        self.assertTrue(any(abs(target["x"] - x) <= 2 and abs(target["y"] - y) <= 2
                            for x, y in map(center, REPLY)))

    def test_rejected_or_stale_receipt(self):
        for fault in ({"ok": False}, {"frame": 16}, {"tool": "skip"}):
            player = self.launch()
            self.assertEqual(step(player, camera(16))[0], "click")
            receipt = camera(20)
            receipt.last_action.update(fault)
            self.assertEqual(step(player, receipt), WAIT)
            self.assertEqual(step(player, camera(36)), WAIT)

    def test_missing_held_or_stale_picture(self):
        for fault in ("missing", "held", "stale"):
            player = self.launch()
            obs = camera(12)
            if fault == "missing":
                obs.frames.pop()
            elif fault == "held":
                obs.held["buttons"] = ["left"]
            else:
                obs.frames[-1] = (0, obs.image)
            self.assertEqual(step(player, obs), WAIT)

    def test_missing_partial_filled_and_extra_marks(self):
        source = picture()
        x, y = center(19)
        for fault in ("missing", "partial", "filled", "extra", "damaged disc"):
            with self.subTest(fault=fault):
                image = source.copy()
                if fault == "missing":
                    paint(image, 19, tile(source, 0))
                elif fault == "partial":
                    image.paste(source.getpixel(center(0)), (x - 10, y - 10, x, y + 10))
                elif fault == "filled":
                    image.paste((15, 15, 15), (x - 3, y - 3, x + 3, y + 3))
                elif fault == "extra":
                    paint(image, 0, tile(source, 19))
                else:
                    paint(image, 28, tile(source, 0))
                self.assertEqual(step(self.launch(), edited(image)), WAIT)

    def test_required_rings_match_our_side(self):
        source = picture()
        self.assertEqual(step(self.launch(), edited(source))[0], "click")
        image = source.copy()
        for index in OPENING:
            paint(image, index, tile(source, 0))
        self.assertEqual(step(self.launch(), edited(image)), WAIT)
        for index in (20, 29, 34, 43):
            paint(image, index, tile(source, 19))
        self.assertEqual(step(self.launch(), edited(image)), WAIT)

    def test_edge_hints_across_the_grid(self):
        source = picture()
        _, box = read_board(picture(12, 512))
        empty, ring, white, black = [tile(source, i) for i in (0, 19, 27, 28)]
        for row in range(8):
            image = source.copy()
            for index in (*OPENING, 27, 28, 35, 36):
                paint(image, index, empty)
            direction = 1 if row < 4 else -1
            for offset, patch in enumerate((ring, white, black)):
                for col in range(8):
                    paint(image, 8 * (row + direction * offset) + col, patch)
            scaled = image.resize((512, 320), Image.Resampling.BILINEAR)
            expected = tuple(255 << (8 * (row + direction * n)) for n in (2, 1))
            self.assertEqual(read_board(scaled, box), (expected, box))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "lab", "output"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    from disc_board import DIAGONAL, OTHER_DIAGONAL, place, read_board
    from gga.protocol import Observation, tools, validate

    helpers = run_path(str(Path(__file__).resolve().parents[1] / "ground/test_board.py"),
                       init_globals=dict(args=args, agent=agent, Observation=Observation,
                                         tools=tools, validate=validate))
    packet, step = helpers["packet"], helpers["step"]
    result = unittest.main(argv=["disc"], verbosity=2, exit=False).result
    passed = result.wasSuccessful() and result.testsRun == 8 and not result.skipped
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "disc_board.py", "action_receipt.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=passed, successful=passed),
                         indent=2), file=stream)
    if not passed:
        sys.exit(1)
