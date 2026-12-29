"""Verify the pictured launch and the first free, moving-target click on SDK packets."""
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


SKIP = "skip", {}


class MovingTargets(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.camera = list(observations("proof", 5))
        cls.start, _, cls.play = cls.camera[0].info["controls"].partition(". ")
        cls.goal = cls.camera[0].info["description"]
        x, y = cls.camera[1].held["pointer"]
        cls.launch = "click", {"x": x, "y": y}
        cls.prefix = [cls.launch, SKIP, SKIP]
        assert [obs.last_action["tool"] for obs in cls.camera[1:4]] == [a[0] for a in cls.prefix]

    def packets(self, play=None, goal=None, start=None, in_goal=False):
        packets = deepcopy(self.camera[:4])
        for obs in packets:
            controls, rule = play or self.play, goal or self.goal
            launch = (start or self.start) + ". "
            if in_goal:
                rule = launch + rule
            else:
                controls = launch + controls
            obs.info.update(controls=controls, description=rule)
        return packets

    def run_prefix(self, packets):
        player = agent.Agent()
        actions = []
        for index, obs in enumerate(packets):
            size = obs.info["width"], obs.info["height"]
            result = player.step(obs, tools(*size))
            action = result.tool, validate(result.tool, result.params, *size)
            actions.append(action)
            if index == len(self.prefix) or action != self.prefix[index]:
                break
        return actions

    def test_original_first_decision(self):
        trial, = observations("trial", 1)
        self.assertEqual(trial.image, self.camera[0].image)
        self.assertEqual(self.run_prefix([trial]), [self.launch])

    def test_first_shot_at_application(self):
        *prefix, (tool, params) = self.run_prefix(self.packets())
        self.assertEqual(prefix, self.prefix)
        self.assertEqual(tool, "click")
        obs = self.camera[3]
        size = obs.info["width"], obs.info["height"]
        sdk = Inputs(SimpleNamespace(viewport=size))
        starts, _, _ = schedule(sdk.steps(tool, params), obs.frame + obs.info["grid_frames"], set(), set())
        # Only inspect the picture drawn before the next input takes effect.
        # The recorded player chose its own shot and gets its own feedback.
        t, jpeg = self.camera[4].frames[-1]
        self.assertEqual(round(t * obs.info["fps"]), starts[0])
        x, y = params["x"], params["y"]
        with Image.open(BytesIO(jpeg)) as image:
            patch = image.crop((x - 10, y - 10, x + 11, y + 11))
            red, green, blue = patch.convert("RGB").split()
            margin = ImageChops.subtract(red, ImageChops.lighter(green, blue))
            self.assertGreater(sum(margin.histogram()[60:]), patch.width * patch.height // 2)

    def test_roles_and_motion(self):
        for reward, danger in (("red", "green"), ("blue", "yellow"), ("green", "red")):
            with self.subTest(reward=reward, danger=danger):
                play = self.play.lower().replace("red", reward)
                goal = self.goal.lower().replace("red", "{}").replace("green", "{}").format(reward, danger)
                gesture, rule = agent.pointer_phrases(play, goal)
                target = targeting.target_intent(gesture, rule, agent.COLOR_NAME)
                self.assertEqual((target.color, target.excluded), (reward, (danger,)))
                self.assertTrue(target.moving and target.learned)
                self.assertFalse(target.unique)

    def test_part_and_whole_in_either_field(self):
        expected = self.run_prefix(self.packets())
        self.assertEqual(expected[-1][0], "click")
        for play, goal in (
            ("Click the moving red fins to tag them.",
             "Tag gliding red sharks for a point each. Stay away from green sharks."),
            ("Left-click the drifting red sails to take a picture.",
             "Avoid green ships. Photograph the floating red ships for points."),
            ("Click the rolling red crystals to scan them.",
             "Scan moving red stones for one point each. Green stones cost a point."),
        ):
            for in_goal in (False, True):
                with self.subTest(play=play, in_goal=in_goal):
                    self.assertEqual(self.run_prefix(self.packets(play, goal, in_goal=in_goal)), expected)

    def test_entry_purpose_and_word_order(self):
        for start in ("Click the white Play icon to sail away",
                      "To take flight, tap the right-facing Play triangle",
                      "Left-click the Play symbol to explore the depths",
                      "Click the Play symbol to enter the fray"):
            with self.subTest(start=start):
                self.assertEqual(self.run_prefix(self.packets(start=start)[:1]), [self.launch])

    def test_delayed_or_competing_launch(self):
        for start in ("Do not " + self.start, "Right-" + self.start, "Double-" + self.start,
                      "Wait for the signal. " + self.start, "Press Enter to start. " + self.start,
                      self.start + " when ready", self.start + " after dark", self.start + " only if lit",
                      "Click the Play icon to begin a preview", "Click the Play triangle to change modes",
                      "Click the Play symbol to review the rules", "Click the Play icon to begin your move",
                      "Click the white triangle pointing right to sail away"):
            with self.subTest(start=start):
                self.assertEqual(self.run_prefix(self.packets(start=start)[:1]), [SKIP])

    def test_missing_symbol_or_incomplete_picture(self):
        for missing in ("single", "gone", "gap"):
            first = self.packets()[0]
            if missing == "single":
                first.frames = first.frames[-1:]
            elif missing == "gone":
                first.image = self.camera[3].image
                first.frames = [(t, first.image) for t, _ in first.frames]
            else:
                first.frames.pop(1)
            with self.subTest(missing=missing):
                self.assertEqual(self.run_prefix([first]), [SKIP])

    def test_conflicting_roles(self):
        for goal in (self.goal.replace("red", "green"), self.goal.replace("green", "red"),
                     self.goal.replace("red", "blue"), self.goal.replace("red", "red or blue"),
                     self.goal.replace("Photograph", "Tag"), self.goal.replace("green jellyfish", "green kites"),
                     self.goal + " Each green hit earns a point.", self.goal + " Never click red bells.",
                     self.goal + " Click blue targets.", self.goal + " Click the moving red bells.",
                     self.goal.partition(". ")[0]):
            with self.subTest(goal=goal):
                self.assertEqual(self.run_prefix(self.packets(goal=goal)), self.prefix + [SKIP])

    def test_failed_or_stale_launch(self):
        for bad in ({"ok": False}, {"run_frame": 4}, {"tool": "skip"}):
            packets = self.packets()
            packets[1].last_action.update(bad)
            with self.subTest(bad=bad):
                self.assertEqual(self.run_prefix(packets), self.prefix + [SKIP])

    def test_active_motion_and_release(self):
        for case in ("missing", "gap", "duplicate", "still", "held", "pending"):
            packets = self.packets()
            obs = packets[-1]
            if case == "missing":
                obs.frames.pop(0)
            elif case == "gap":
                obs.frames.pop(1)
            elif case == "duplicate":
                obs.frames[0] = obs.frames[1]
            elif case == "still":
                obs.frames = [(t, obs.image) for t, _ in obs.frames]
            elif case == "held":
                obs.held["buttons"] = ["left"]
            else:
                obs.program_left_s = 0.2
            with self.subTest(case=case):
                self.assertEqual(self.run_prefix(packets), self.prefix + [SKIP])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("modules", "kit", "lab", "output"):
        cli.add_argument(name, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    from gga.inputs import Inputs, schedule
    from gga.protocol import Observation, tools, validate
    import targeting

    helpers = run_path(str(Path(__file__).resolve().parents[1] / "launch/test_aim.py"),
                       init_globals=dict(args=args, Observation=Observation))
    observations = helpers["observations"]
    result = unittest.main(argv=["aim"], verbosity=2, exit=False).result
    if not result.wasSuccessful() or result.testsRun != 10 or result.skipped:
        sys.exit(1)
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "directed.py", "targeting.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=True), indent=2), file=stream)
