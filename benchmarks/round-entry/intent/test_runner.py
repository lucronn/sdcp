"""Replay the printed key and the first approach from the registered cameras."""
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


def caption(text, *, hide_start=False):
    """Add text away from the keycap, keeping the original lower caption."""
    obs, = packets("trial", 1)
    with Image.open(BytesIO(obs.image)) as source:
        image = source.convert("RGB")
    draw = ImageDraw.Draw(image)
    if hide_start:
        draw.rectangle((0, 112, 315, 170), fill="#192235")
    draw.rectangle((323, 135, 639, 215), fill="#192235")
    draw.text((480, 175), text, anchor="mm", font=ImageFont.load_default(size=24), fill="white")
    data = BytesIO()
    image.save(data, "JPEG", quality=95)
    obs.image = data.getvalue()
    obs.frames = [(t, obs.image) for t, _ in obs.frames]
    return obs


class RunnerTests(unittest.TestCase):
    def test_keycap_survives_the_longer_footer_word(self):
        first, = packets("trial", 1)
        self.assertEqual(first.image, packets("proof", 1)[0].image)
        key, = agent.key_prompt(first.image, "Space", positions=True)
        left, top, right, bottom = key
        self.assertTrue(left < 88 / 640 < right and top < 145 / 400 < bottom)
        self.assertFalse(agent.key_prompt(first.image, "Enter"))
        self.assertEqual(step(agent.Agent(), first), START)

    def test_key_inside_an_ordinary_word(self):
        for word in ("Center", "CENTER", "Reenter", "Spaced", "Spaces"):
            with self.subTest(word=word):
                self.assertEqual(step(agent.Agent(), caption(word)), START)
                self.assertEqual(step(agent.Agent(), caption(word, hide_start=True)), SKIP)
        self.assertEqual(step(agent.Agent(), caption("Space", hide_start=True)), START)

    def test_competing_or_ambiguous_print(self):
        for text in ("Enter", "Press ENTER", "Space or Enter", "Space or ???"):
            with self.subTest(text=text):
                self.assertEqual(step(agent.Agent(), caption(text)), SKIP)

    def test_restricted_launch(self):
        for rule in ("Wait for the signal.", "Space is disabled.", "Press Enter to begin.",
                     "The race is closed.", "Only after the bell may you start."):
            with self.subTest(rule=rule):
                intro, = packets("trial", 1)
                intro.info["description"] += " " + rule
                self.assertEqual(step(agent.Agent(), intro), SKIP)

    def approach(self, stream):
        """Run only through the first decision that can change the recorded path."""
        player = agent.Agent()
        self.assertEqual(step(player, stream[0]), START)
        for obs in stream[1:-1]:
            self.assertEqual(step(player, obs), SKIP)
        return step(player, stream[-1])

    def test_jump_on_the_control_grid_before_contact(self):
        sdk = Inputs(SimpleNamespace(viewport=(640, 400)))
        for role in ("proof", "ranked"):
            with self.subTest(role=role):
                stream = packets(role, 8)
                self.assertEqual([o.last_action["tool"] for o in stream[1:]], ["press_key"] + ["skip"] * 6)
                tool, params = self.approach(stream)
                self.assertEqual(tool, "sequence")
                sdk.check_static(tool, params)
                steps = sdk.steps(tool, params)
                last = stream[-1]
                grid = last.info["grid_frames"]
                starts, _, _ = schedule(steps, last.frame + grid, set(), set())
                jump, = [t for t, s in zip(starts, steps, strict=True) if s["keys"] == ["Space"]]
                control = packets("proof", 9)[-1].program[0]
                self.assertEqual(control["keys"], ["Space"])
                self.assertEqual(jump // grid, control["start_frame"] // grid)
                self.assertEqual(starts[-1] - jump, control["end_frame"] - control["start_frame"])
                self.assertEqual(steps[-1], {"keys": [], "duration_frames": 0})
                gaps = []
                for obs in stream[-2:]:
                    floor, boxes = agent.runner_objects(agent.game_thumbnail(obs.image, 384))
                    actor, obstacle = sorted(boxes)
                    self.assertTrue(all(0 < floor - b <= 3 for _, _, _, b in boxes))
                    gaps.append(obstacle[0] - actor[2])
                self.assertGreater(gaps[0], gaps[1])
                contact = last.frame + grid * gaps[1] / (gaps[0] - gaps[1])
                self.assertLess(starts[-1], contact)

    def test_conflicting_jump_does_not_override_the_launch(self):
        for rule in ("Use W to jump.", "Jump with Enter.", "Use ArrowUp to jump.",
                     "Use Space to crouch.", "You must not jump.", "Only jump when the lamp is green."):
            with self.subTest(rule=rule):
                stream = packets("ranked", 8)
                for obs in stream:
                    obs.info["description"] += " " + rule
                self.assertEqual(self.approach(stream), SKIP)

    def test_unconfirmed_start_or_incomplete_motion(self):
        for fault in ("missing", "denied", "held", "pending", "stale", "gap", "still"):
            with self.subTest(fault=fault):
                stream = packets("ranked", 8)
                last = stream[-1]
                if fault == "missing":
                    stream[1].last_action = {}
                elif fault == "denied":
                    stream[1].last_action["ok"] = False
                elif fault == "held":
                    last.held["keys"] = ["Space"]
                elif fault == "pending":
                    last.program_left_s = .1
                elif fault == "stale":
                    last.last_action = stream[-2].last_action
                elif fault == "gap":
                    last.frames.pop(1)
                else:
                    last.frames = [(t, last.image) for t, _ in last.frames]
                self.assertEqual(self.approach(stream), SKIP)

    def test_direction_of_approach(self):
        stream = packets("ranked", 8)[2:]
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
    passed = result.wasSuccessful() and result.testsRun == 8 and not result.skipped
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "button_print.py", "action_receipt.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=passed, successful=passed),
                         indent=2), file=stream)
    if not passed:
        sys.exit(1)
