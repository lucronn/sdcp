"""Check first shots against future camera frames and contradictory scoring rules."""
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

from PIL import Image, ImageChops


WAIT = "skip", {}


class ColoredPenalty(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.camera = [packet("aim", frame, "trial") for frame in range(4, 33, 4)]
        cls.controls = cls.camera[0].info["controls"]
        cls.goal = cls.camera[0].info["description"]
        cls.command, _, cls.penalty = cls.controls.partition(". ")
        assert cls.penalty == "A green hit counts as a miss."
        x, y = cls.camera[1].held["pointer"]
        cls.launch = "click", {"x": x, "y": y}
        assert cls.camera[1].last_action["tool"] == "click"
        assert all(obs.last_action["tool"] == "skip" for obs in cls.camera[2:])

    def replay(self, controls=None, goal=None, packets=None):
        """Stop at the first decision which would change the recorded history."""
        player = agent.Agent()
        if packets is None:
            packets = deepcopy(self.camera)
        for obs in packets:
            obs.info.update(controls=controls or self.controls, description=goal or self.goal)
            reply = step(player, obs)
            if obs.frame == 4:
                if reply == WAIT:
                    return None
                self.assertEqual(reply, self.launch)
            elif reply != WAIT:
                return obs.frame, reply

    def test_scheduled_shot_on_visible_target(self):
        shot = self.replay()
        self.assertIsNotNone(shot)
        frame, (tool, point) = shot
        self.assertEqual((frame, tool), (16, "click"))
        info = self.camera[0].info
        sdk = Inputs(SimpleNamespace(viewport=(info["width"], info["height"])))
        starts, end, _ = schedule(sdk.steps(tool, point), frame + info["grid_frames"], set(), set())
        # Only the test reads pictures after the first altered action.
        later = self.camera[4].frames[-1:] + self.camera[5].frames[:2]
        self.assertEqual([round(t * info["fps"]) for t, _ in later], list(range(starts[0], end + 1)))
        x, y = point["x"], point["y"]
        for _, jpeg in later:
            with Image.open(BytesIO(jpeg)) as image:
                red, green, blue = image.crop((x - 6, y - 6, x + 7, y + 7)).convert("RGB").split()
                margin = ImageChops.subtract(red, ImageChops.lighter(green, blue))
                self.assertGreater(sum(margin.histogram()[60:]), margin.width * margin.height // 2)
                self.assertGreater(margin.getpixel((6, 6)), 60)

    def test_singular_and_plural_penalties(self):
        expected = self.replay()
        self.assertIsNotNone(expected)
        for phrase in ("Each green shot counts as a miss.", "Every green click counts as a miss.",
                       "Any green hit registers as a miss.", "Green hits count as misses."):
            with self.subTest(phrase=phrase):
                self.assertEqual(self.replay(self.command + ". " + phrase), expected)

    def test_penalty_in_either_field_and_without_a_second_warning(self):
        expected = self.replay()
        self.assertIsNotNone(expected)
        self.assertEqual(self.replay(self.penalty + " " + self.command + "."), expected)
        self.assertEqual(self.replay(self.command + ".", self.goal + " " + self.penalty), expected)
        self.assertEqual(self.replay(goal=self.goal.partition(" while avoiding")[0] + "."), expected)

    def test_other_target_and_penalty_colors(self):
        controls = "Left-click a moving blue target to score one point. A red hit counts as a miss."
        goal = "Hit as many drifting blue targets as you can."
        self.assertEqual(agent.shot_roles(controls.lower(), goal.lower()),
                         ("left click to shoot", "hit moving blue targets. avoid red targets."))
        self.assertIsNone(agent.shot_roles(controls.lower().replace("red", "blue"), goal.lower()))

    def test_contradictory_color_and_reward(self):
        for phrase in ("A red hit counts as a miss.", "A blue hit counts as a miss.",
                       "A green hit counts as a miss. Each green hit earns a point.",
                       "A green hit counts as a miss. A red hit costs one point."):
            with self.subTest(phrase=phrase):
                self.assertIsNone(self.replay(self.command + ". " + phrase))
        reversed_goal = self.goal.replace("red targets", "green targets").replace("green ones", "red ones")
        self.assertIsNone(self.replay(goal=reversed_goal))

    def test_qualifications_and_extra_commands(self):
        for suffix in (" only when lit.", " unless moving.", " if the bell rings.", " after time expires.",
                       ". Never click red targets.", ". Right-click red targets.", ". Click blue targets instead.",
                       ". Hold the button down."):
            with self.subTest(suffix=suffix):
                self.assertIsNone(self.replay(self.controls.rstrip(".") + suffix))

    def test_penalty_cannot_grant_a_gesture(self):
        for controls in (self.penalty, "Every green click counts as a miss.",
                         self.controls.replace("Left-click", "Right-click")):
            with self.subTest(controls=controls):
                self.assertIsNone(self.replay(controls))

    def test_missing_launch_or_motion_evidence(self):
        for fault in ("failed", "held", "stale", "missing", "static"):
            with self.subTest(fault=fault):
                packets = deepcopy(self.camera[:4])
                current = packets[-1]
                if fault == "failed":
                    packets[1].last_action["ok"] = False
                elif fault == "held":
                    current.held["buttons"] = ["left"]
                elif fault == "stale":
                    current.frames[-1] = (0, current.image)
                elif fault == "missing":
                    current.frames.pop()
                else:
                    current.frames = [(t, current.image) for t, _ in current.frames]
                self.assertIsNone(self.replay(packets=packets))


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

    helpers = run_path(str(Path(__file__).resolve().parents[1] / "ground/test_board.py"),
                       init_globals=dict(args=args, Observation=Observation, tools=tools, validate=validate))
    packet, step = helpers["packet"], helpers["step"]
    result = unittest.main(argv=["aim"], verbosity=2, exit=False).result
    passed = result.wasSuccessful() and result.testsRun == 8 and not result.skipped
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "targeting.py", "action_receipt.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=passed, successful=passed),
                         indent=2), file=stream)
    if not passed:
        sys.exit(1)
