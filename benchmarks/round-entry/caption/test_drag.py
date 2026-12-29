"""Replay a directed delivery through the first changed decision."""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from math import dist
from pathlib import Path
from runpy import run_path
import sys
import unittest

from PIL import Image, ImageDraw


SKIP = "skip", {}


def replay(*, controls=None, goal=None, packets=None):
    player = agent.Agent()
    for obs, recorded in zip(deepcopy(packets or history), turns):
        if controls is not None:
            obs.info["controls"] = controls
        if goal is not None:
            obs.info["description"] = goal
        action = camera["step"](player, obs)
        if action != (recorded["tool"], recorded["params"]) or obs.frame == 12:
            return obs.frame, action


def recode(*, competitor=None):
    packets = deepcopy(history)
    obs = packets[-1]
    # Every picture in the active packet shows the same scene. Give the
    # control and both sightings of a competing piece identical encoding.
    assert all(pic == obs.image for _, pic in obs.frames)
    with Image.open(BytesIO(obs.image)) as frame:
        image = frame.convert("RGB")
    if competitor:
        sample, x, y, side = competitor
        ink = image.getpixel(sample)
        ImageDraw.Draw(image).rectangle((x, y, x + side - 1, y + side - 1), fill=ink)
    stream = BytesIO()
    image.save(stream, format="JPEG", quality=90)
    obs.image = stream.getvalue()
    obs.frames = [(t, obs.image) for t, _ in obs.frames]
    return packets


class DirectedDelivery(unittest.TestCase):
    def assert_delivery(self, **changes):
        frame, (tool, params) = replay(**changes)
        self.assertEqual((frame, tool), (12, "drag"))
        for keys in (("x", "y"), ("x2", "y2")):
            self.assertLessEqual(dist([params[k] for k in keys], [expected[k] for k in keys]), 2)

    def test_recorded_delivery(self):
        self.assert_delivery()

    def test_paraphrases(self):
        for controls, goal in (
            (command.replace("left mouse", "primary").replace("release it there", "let go there"), objective),
            (command, objective.replace("Send", "Deliver").replace("as possible", "as you can")),
            (command.replace("ball", "marble").replace("square", "tray"),
             objective.replace("balls", "marbles").replace("square", "tray")),
            (command, objective.split(". ")[0] + "."),
        ):
            with self.subTest(controls=controls, goal=goal):
                self.assert_delivery(controls=controls, goal=goal)

    def test_waypoint_or_unsupported_gesture(self):
        for original, replacement in (
            (" and release it there", ""), ("there", "beyond it"), ("there", "there after the alarm"),
            ("to the blue", "through the blue"), ("left mouse", "right mouse"),
            ("drag", "launch"), ("release it there", "release it there and press Enter"),
        ):
            with self.subTest(replacement=replacement):
                self.assertEqual(replay(controls=command.replace(original, replacement))[1], SKIP)

    def test_endpoints_must_agree(self):
        for original, replacement in (
            ("red", "green"), ("blue", "orange"), ("balls", "blocks"), ("square", "tray"),
            ("red balls as possible through the blue square", "blue squares as possible through the red ball"),
            ("red balls", "balls"), ("blue square", "square"),
        ):
            with self.subTest(replacement=replacement):
                self.assertEqual(replay(goal=objective.replace(original, replacement))[1], SKIP)

    def test_unknown_or_restricted_goal(self):
        for original, replacement in (
            ("Send", "Launch"), ("Send", "Never send"), ("through", "past"),
            ("square.", "square to the orange gate."), ("square.", "square only if it is open."),
            ("a point", "a penalty"), ("positions.", "positions. Do not drag any balls."),
        ):
            with self.subTest(replacement=replacement):
                self.assertEqual(replay(goal=objective.replace(original, replacement))[1], SKIP)

    def test_competing_pieces(self):
        self.assert_delivery(packets=recode())
        for sample in ((expected["x2"], expected["y2"]), (expected["x"], expected["y"])):
            for x, y, side in ((396, 181, 9), (350, 150, 24), (80, 66, 79)):
                with self.subTest(sample=sample, side=side):
                    packets = recode(competitor=(sample, x, y, side))
                    self.assertEqual(replay(packets=packets), (12, SKIP))

    def test_corner_support(self):
        # Both outlines overlap the large bounding box. Only the thicker
        # one meets the region fill threshold on its own.
        for thickness in (1, 2):
            mask = Image.new("L", (200, 200))
            mask.paste(255, (38, 30, 88, 80))
            mask.paste(255, (34, 76, 34 + thickness, 84))
            mask.paste(255, (34, 84 - thickness, 42, 84))
            for angle in (0, 90, 180, 270):
                with self.subTest(thickness=thickness, angle=angle):
                    rotated = mask.rotate(angle)
                    self.assertEqual(len(agent.component_boxes(rotated)), 2)
                    boxes = directed.delivery_boxes(rotated, agent.component_boxes)
                    self.assertEqual(len(boxes), 1 if thickness == 1 else 2)
                    self.assertTrue(any(r - l == b - t == 50 for l, t, r, b in boxes))

    def test_rejected_launch_and_held_inputs(self):
        packets = deepcopy(history)
        packets[1].last_action["ok"] = False
        self.assertEqual(replay(packets=packets), (12, SKIP))
        for kind, held in (("keys", ["Space"]), ("buttons", ["left"])):
            packets = deepcopy(history)
            packets[-1].held[kind] = held
            self.assertEqual(replay(packets=packets), (12, SKIP))

    def test_needs_two_consistent_sightings(self):
        packets = deepcopy(history)
        packets[-1].frames = packets[-1].frames[-1:]
        self.assertEqual(replay(packets=packets), (12, SKIP))
        packets = recode(competitor=((expected["x2"], expected["y2"]), 80, 66, 79))
        packets[-1].image = history[-1].image
        packets[-1].frames[-1] = history[-1].frames[-1]
        self.assertEqual(replay(packets=packets), (12, SKIP))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "lab", "output"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    import directed
    from gga.protocol import Observation, tools, validate

    pairs = args.lab / "pairs"
    for name, pin in (
        ("drag-trial/turns.jsonl", "f86eb27038e80336cc65620c7045e53ddf3cb39db1469b7367862f5693434ca0"),
        ("drag-trial/camera-requests.jsonl", "a4e9fb708cbf8915cab38bae5f12946c5cb0bd2e01ff69a6fa77465b0fe84fc2"),
        ("drag-trial/pictures.json", "bd1d7617a555c39bdcdb57a9caeb14bb8fe521040f2df9adbc0eff965b9410c4"),
        ("drag-proof/turns.jsonl", "3a877a44624a424ea4ba58f3f4864bc2bf619bd2831c57626acddc402525b638"),
    ):
        assert sha256((pairs / name).read_bytes()).hexdigest() == pin
    root = Path(__file__).resolve().parents[1]
    camera = run_path(str(root / "ground/test_board.py"),
                      init_globals=dict(args=args, Observation=Observation, tools=tools, validate=validate))
    history = [camera["packet"]("drag", n, "trial") for n in (4, 8, 12)]
    turns = [json.loads(line) for line in (pairs / "drag-trial/turns.jsonl").read_bytes().splitlines()[:3]]
    assert [row["tool"] for row in turns] == ["press_key", "skip", "skip"]
    for obs, turn in zip(history, turns):
        assert obs.frame == turn["frame"] and sha256(obs.image).hexdigest() == turn["image_sha256"]
    proof = json.loads((pairs / "drag-proof/turns.jsonl").read_bytes().splitlines()[2])
    assert proof["frame"] == 12 and proof["tool"] == "drag" and proof["image_sha256"] == turns[-1]["image_sha256"]
    expected = proof["params"]
    command, objective = history[-1].info["controls"], history[-1].info["description"]
    result = unittest.main(argv=["drag"], verbosity=2, exit=False).result
    successful = result.wasSuccessful() and result.testsRun == 9 and not result.skipped
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "directed.py", "targeting.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, successful=successful), indent=2), file=stream)
    if not successful:
        sys.exit(1)
