"""Replay an acknowledged launch up to the first grounded jump on a striped track."""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import sys
from types import SimpleNamespace
import unittest

from PIL import Image, ImageOps


START = "press_key", {"key": "Space"}
SKIP = "skip", {}


def recode(jpeg, variant):
    with Image.open(BytesIO(jpeg)) as source:
        image = source.convert("RGB")
    if variant == "mirror":
        image = ImageOps.mirror(image)
    elif variant == "raised track":
        image.paste(image.crop((0, 80, 640, 360)), (0, 40))
    elif variant == "airborne":
        image.paste(image.crop((54, 246, 153, 300)), (54, 224))
        image.paste(image.getpixel((161, 290)), (54, 278, 153, 300))
    elif variant == "plain band":
        image.paste(image.getpixel((0, 302)), (0, 300, 640, 314))
    elif variant == "clipped":
        image = image.crop((74, 0, 714, 400))
        image.paste(image.crop((540, 0, 541, 400)).resize((74, 400)), (566, 0))
    else:
        assert variant == "control"
    stream = BytesIO()
    image.save(stream, "JPEG", quality=95, subsampling=0)
    return stream.getvalue()


def changed_track(variant):
    stream = deepcopy(history)
    for obs in stream[2:]:
        obs.frames = [(t, recode(jpeg, variant)) for t, jpeg in obs.frames]
        obs.image = obs.frames[-1][1]
    return stream


def measured_gap(jpeg):
    """Read the two bright faces on this camera independently of the player's lane detector."""
    with Image.open(BytesIO(jpeg)) as image:
        ink = image.getchannel("R").point([0] * 180 + [255] * 76)
    runner = ink.crop((0, 268, 204, 289)).getbbox()
    obstacle = ink.crop((204, 268, 640, 289)).getbbox()
    return 204 + obstacle[0] - runner[2]


class RunnerTests(unittest.TestCase):
    def approach(self, stream):
        # A different action invalidates every later observation in the tape.
        player = agent.Agent()
        self.assertEqual(step(player, stream[0]), START)
        for obs in stream[1:-1]:
            self.assertEqual(step(player, obs), SKIP, obs.frame)
        return step(player, stream[-1])

    def test_tap_before_measured_contact(self):
        stream = deepcopy(history)
        last = stream[-1]
        tool, params = self.approach(stream)
        self.assertEqual(tool, "sequence")
        sdk = Inputs(SimpleNamespace(viewport=(last.info["width"], last.info["height"])))
        sdk.check_static(tool, params)
        steps = sdk.steps(tool, params)
        grid = last.info["grid_frames"]
        starts, _, _ = schedule(steps, last.frame + grid, set(), set())
        self.assertEqual([s["keys"] for s in steps], [[], ["Space"], []])
        self.assertEqual(starts[2] - starts[1], round(.1 * last.info["fps"]))
        previous, current = [measured_gap(o.image) for o in stream[-2:]]
        self.assertGreater(previous, current)
        contact = last.frame + grid * current / (previous - current)
        self.assertLess(starts[2], contact)
        self.assertLessEqual(contact - starts[1], 2 * grid)

    def test_grounded_pair(self):
        fronts = []
        for obs in history[2:]:
            image = agent.game_thumbnail(obs.image, 384)
            floor, boxes, striped = agent.runner_scene(image)
            self.assertTrue(striped)
            self.assertAlmostEqual(floor / image.height, 300 / 400, delta=1 / image.height)
            actor, obstacle = sorted(boxes)
            self.assertTrue(all(0 < floor - b <= 3 for _, _, _, b in boxes))
            self.assertTrue(actor[0] < 63 < actor[2] < obstacle[0])
            fronts.append(obstacle[0])
        self.assertTrue(all(a > b for a, b in zip(fronts, fronts[1:])))

    def test_reflected_and_raised_track(self):
        expected = self.approach(deepcopy(history))
        self.assertEqual(expected[0], "sequence")
        for variant in ("control", "mirror", "raised track"):
            with self.subTest(variant=variant):
                self.assertEqual(self.approach(changed_track(variant)), expected)

    def test_missing_ground_or_partial_body(self):
        for variant in ("airborne", "plain band", "clipped"):
            with self.subTest(variant=variant):
                self.assertEqual(self.approach(changed_track(variant)), SKIP)

    def test_retreat_and_stationary_obstacle(self):
        for reverse in (True, False):
            stream = deepcopy(history)
            images = [pic for obs in stream[2:] for _, pic in obs.frames]
            grid = stream[-1].info["grid_frames"]
            # Repeating one grid preserves intra-grid differences but loses the approach.
            replacement = iter(reversed(images) if reverse else images[-grid:] * len(stream[2:]))
            for obs in stream[2:]:
                obs.frames = [(t, next(replacement)) for t, _ in obs.frames]
                obs.image = obs.frames[-1][1]
            self.assertEqual(self.approach(stream), SKIP)

    def test_receipt_and_release_required(self):
        for fault in ("missing", "rejected", "stale", "held", "pending"):
            with self.subTest(fault=fault):
                stream = deepcopy(history)
                if fault == "missing":
                    stream[1].last_action = {}
                elif fault == "rejected":
                    stream[1].last_action["ok"] = False
                elif fault == "stale":
                    stream[-1].last_action = stream[-2].last_action
                elif fault == "held":
                    stream[-1].held["keys"] = ["Space"]
                else:
                    stream[-1].program_left_s = .1
                self.assertEqual(self.approach(stream), SKIP)

    def test_incomplete_or_frozen_motion(self):
        for frozen in (True, False):
            stream = deepcopy(history)
            last = stream[-1]
            if frozen:
                last.frames = [(t, last.image) for t, _ in last.frames]
            else:
                last.frames.pop(1)
            self.assertEqual(self.approach(stream), SKIP)

    def test_conflict_or_restriction(self):
        for rule in ("Use W to jump.", "Use Space to crouch.", "You must not jump.",
                     "Only jump when the lamp is green."):
            with self.subTest(rule=rule):
                stream = deepcopy(history)
                for obs in stream:
                    obs.info["description"] += " " + rule
                self.assertEqual(self.approach(stream), SKIP)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("modules", "kit", "lab", "output"):
        cli.add_argument(name, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    from gga.inputs import Inputs, schedule
    from gga.protocol import Observation, tools, validate

    folder = args.lab / "pairs/runner-trial"
    for name, pin in (
        ("turns.jsonl", "d3caa8af237e27b5ae2af78a8a6ed2523a79cc4d80270c255faf5fa47066057d"),
        ("pictures.json", "3ddcf3d2e8422149c4ef4d8bfbd9f7155f7b895a18dc968ea4a12c20f4f7004a"),
        ("camera-requests.jsonl", "395517207d0a1eabdc1e56955931876db72cd630731695a1426fecbaf9d7ed9a"),
    ):
        assert sha256((folder / name).read_bytes()).hexdigest() == pin
    camera = run_path(str(Path(__file__).resolve().parents[1] / "ground/test_board.py"),
                      init_globals=dict(args=args, Observation=Observation, tools=tools, validate=validate))
    step = camera["step"]
    history = [camera["packet"]("runner", frame, "trial") for frame in range(4, 33, 4)]
    turns = [json.loads(line) for line in (folder / "turns.jsonl").read_bytes().splitlines()[:8]]
    assert [(r["tool"], r["params"]) for r in turns] == [START] + [SKIP] * 7
    for obs, row in zip(history, turns, strict=True):
        assert obs.frame == row["frame"] and sha256(obs.image).hexdigest() == row["image_sha256"]
    result = unittest.main(argv=["runner"], verbosity=2, exit=False).result
    successful = result.wasSuccessful() and result.testsRun == 8 and not result.skipped
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "button_print.py", "action_receipt.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, successful=successful), indent=2), file=stream)
    if not successful:
        sys.exit(1)
