"""Replay shared-key launches and the first approach on registered camera packets."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import sys
from types import SimpleNamespace
import unittest

from PIL import Image, ImageDraw, ImageFont


START = "press_key", {"key": "Space"}
SKIP = "skip", {}


def with_caption(text):
    """Add a second caption beside the original command on a still title."""
    obs, = packets("trial", 1)
    with Image.open(BytesIO(obs.image)) as source:
        image = source.convert("RGB")
    draw = ImageDraw.Draw(image)
    draw.rectangle((330, 180, 620, 245), fill="#192235")
    draw.text((475, 212), text, anchor="mm", font=ImageFont.load_default(size=24), fill="white")
    data = BytesIO()
    image.save(data, "JPEG", quality=95)
    obs.image = data.getvalue()
    obs.frames = [(t, obs.image) for t, _ in obs.frames]
    return obs


class RunnerTests(unittest.TestCase):
    def test_original_print_and_duplicate_jump_key(self):
        first, = packets("trial", 1)
        self.assertEqual(first.image, packets("proof", 1)[0].image)
        keys = agent.key_prompt(first.image, "Space", positions=True)
        self.assertEqual(len(keys), 2)
        self.assertEqual(sum(top >= .8 for _, top, _, _ in keys), 1)
        self.assertFalse(agent.key_prompt(first.image, "Enter"))
        self.assertEqual(step(agent.Agent(), first), START)

    def test_other_print_and_competing_key(self):
        for text in ("Timer", "Score", "Enter", "Press ENTER", "Space or Enter", "Space or ???"):
            with self.subTest(text=text):
                expected = START if text in ("Timer", "Score") else SKIP
                self.assertEqual(step(agent.Agent(), with_caption(text)), expected)

    def test_conflicting_or_restricted_launch(self):
        for rule in ("The route is closed.", "Wait for the signal.", "Space is disabled.",
                     "Press Enter to begin.", "Only after the bell may you start."):
            with self.subTest(rule=rule):
                obs, = packets("trial", 1)
                obs.info["description"] += " " + rule
                self.assertEqual(step(agent.Agent(), obs), SKIP)

    def test_release_before_motion(self):
        launch, pending, active = packets("ranked", 3)
        player = agent.Agent()
        self.assertEqual(step(player, launch), START)
        self.assertEqual(pending.held["keys"], ["Space"])
        self.assertEqual(step(player, pending), SKIP)
        game = player.unfamiliar
        self.assertIsNotNone(game.entry)
        self.assertIsNone(game.runner.previous_time)
        self.assertEqual(step(player, active), SKIP)
        self.assertIsNone(game.entry)
        self.assertEqual(game.runner.previous_time, active.elapsed_s)

    def test_missing_or_denied_receipt_and_pending_release(self):
        for fault in ("missing", "denied", "held", "pending", "still"):
            with self.subTest(fault=fault):
                launch, pending, active = packets("ranked", 3)
                if fault == "missing":
                    pending.last_action = {}
                elif fault == "denied":
                    pending.last_action["ok"] = False
                elif fault == "held":
                    active.held["keys"] = ["Space"]
                elif fault == "pending":
                    active.program_left_s = .1
                else:
                    active.frames = [(t, active.image) for t, _ in active.frames]
                player = agent.Agent()
                self.assertEqual(step(player, launch), START)
                self.assertEqual(step(player, pending), SKIP)
                self.assertEqual(step(player, active), SKIP)
                self.assertIsNotNone(player.unfamiliar.entry)
                self.assertIsNone(player.unfamiliar.runner.previous_time)

    def first_approach(self, stream):
        """Stop at the first input that could change the recorded trajectory."""
        player = agent.Agent()
        self.assertEqual(step(player, stream[0]), START)
        for obs in stream[1:-1]:
            self.assertEqual(step(player, obs), SKIP)
        return step(player, stream[-1])

    def test_takeoff_and_release_against_recorded_control(self):
        control = packets("proof", 10)[-1].program[0]
        self.assertEqual(control["keys"], ["Space"])
        sdk = Inputs(SimpleNamespace(viewport=(640, 400)))
        for role in ("ranked", "proof"):
            with self.subTest(role=role):
                stream = packets(role, 9)
                self.assertEqual([o.last_action["tool"] for o in stream[1:]], ["press_key"] + ["skip"] * 7)
                tool, params = self.first_approach(stream)
                self.assertEqual(tool, "sequence")
                sdk.check_static(tool, params)
                steps = sdk.steps(tool, params)
                last = stream[-1]
                starts, _, _ = schedule(steps, last.frame + last.info["grid_frames"], set(), set())
                jump, = [t for t, s in zip(starts, steps, strict=True) if s["keys"] == ["Space"]]
                self.assertAlmostEqual(jump, control["start_frame"], delta=1)
                self.assertEqual(starts[-1] - jump, control["end_frame"] - control["start_frame"])
                self.assertEqual(steps[-1], {"keys": [], "duration_frames": 0})

    def test_no_jump_with_missing_evidence_or_pending_input(self):
        for fault in ("missing", "stale", "held", "pending", "still"):
            with self.subTest(fault=fault):
                stream = packets("ranked", 9)
                last = stream[-1]
                if fault == "missing":
                    last.frames.pop(1)
                elif fault == "stale":
                    last.last_action = stream[-2].last_action
                elif fault == "held":
                    last.held["keys"] = ["Space"]
                elif fault == "pending":
                    last.program_left_s = .1
                else:
                    last.frames = [(t, last.image) for t, _ in last.frames]
                self.assertEqual(self.first_approach(stream), SKIP)

    def test_stable_feet_above_a_striped_track(self):
        fronts = []
        for obs in packets("ranked", 9)[2:]:
            image = agent.game_thumbnail(obs.image, 384)
            floor, boxes = agent.runner_objects(image)
            self.assertAlmostEqual(floor, 304 * image.width / obs.info["width"], delta=1)
            actor, obstacle = sorted(boxes)
            self.assertTrue(all(0 < floor - b <= 3 for _, _, _, b in boxes))
            self.assertLess(actor[0], 69)
            self.assertGreater(actor[2], 69)
            fronts.append(obstacle[0])
        self.assertTrue(all(a > b for a, b in zip(fronts, fronts[1:])))

    def test_mirrored_motion_static_and_retreating(self):
        stream = packets("ranked", 9)[2:]
        images = [agent.game_thumbnail(obs.image, 384) for obs in stream]
        for mirror in (False, True):
            for sequence, expected in ((images, ["sequence"]), (images[::-1], []),
                                       ([images[-1]] * len(images), [])):
                runner = agent.Runner("Space")
                actions = []
                for obs, image in zip(stream, sequence, strict=True):
                    if mirror:
                        image = image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                    tool, _ = runner.decide(image, obs)
                    if tool != "skip":
                        actions.append(tool)
                self.assertEqual(actions, expected)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "lab", "output"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    from gga.inputs import Inputs, schedule
    from gga.protocol import Observation, tools, validate

    helpers = run_path(str(Path(__file__).resolve().parents[1] / "ground/test_runner.py"),
                       init_globals=dict(args=args, agent=agent, Observation=Observation,
                                         tools=tools, validate=validate))
    packets, step = helpers["packets"], helpers["step"]
    result = unittest.main(argv=["runner"], verbosity=2, exit=False).result
    passed = result.wasSuccessful() and result.testsRun == 9 and not result.skipped
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "button_print.py", "action_receipt.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=passed, successful=passed),
                         indent=2), file=stream)
    if not passed:
        sys.exit(1)
