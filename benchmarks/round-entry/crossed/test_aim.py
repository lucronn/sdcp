"""Check the first released shot against the recorded SDK camera interval."""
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


class AimTransfer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.camera = list(observations("proof", 6))
        cls.original = list(observations("trial", 3))
        cls.controls = cls.camera[0].info["controls"]
        cls.start, _, cls.goal = cls.camera[0].info["description"].partition(". ")
        x, y = cls.camera[1].held["pointer"]
        cls.launch = "click", {"x": x, "y": y}

    def packets(self, controls=None, goal=None, start=None):
        packets = deepcopy(self.camera[:4])
        for obs in packets:
            obs.info.update(controls=controls or self.controls,
                            description=(start or self.start) + ". " + (goal or self.goal))
        return packets

    def test_original_launch_and_missing_receipt(self):
        self.assertEqual(self.camera[0].image, self.original[0].image)
        self.assertEqual(replies(deepcopy(self.original)), [self.launch, SKIP, SKIP])

    def test_first_shot_at_application(self):
        # These cameras precede any shot by the recorded player. Check the
        # predicted point against the later pictures without assuming a score.
        earlier = self.camera[:4]
        self.assertTrue(all(not obs.held["buttons"] for obs in earlier[2:]))
        *actions, (tool, params) = replies(deepcopy(earlier))
        self.assertEqual(actions, [self.launch, SKIP, SKIP])
        self.assertEqual(tool, "click")
        obs = earlier[-1]
        size = obs.info["width"], obs.info["height"]
        sdk = Inputs(SimpleNamespace(viewport=size))
        first = obs.frame + obs.info["grid_frames"]
        starts, end, _ = schedule(sdk.steps(tool, params), first, set(), set())
        later = [self.camera[4].frames[-1], *self.camera[5].frames[:2]]
        self.assertEqual([round(t * obs.info["fps"]) for t, _ in later], list(range(starts[0], end + 1)))
        x, y = params["x"], params["y"]
        for _, jpeg in later:
            with Image.open(BytesIO(jpeg)) as image:
                # The moving objects have bright centers and saturated rims.
                patch = image.crop((x - 10, y - 10, x + 11, y + 11))
                red, green, blue = patch.convert("RGB").split()
                margin = ImageChops.subtract(red, ImageChops.lighter(green, blue))
                self.assertGreater(sum(margin.histogram()[60:]), patch.width * patch.height // 2)

    def test_motion_and_number_are_independent(self):
        intent = targeting.target_intent(self.controls.lower(), self.goal.lower(), agent.COLOR_NAME)
        self.assertEqual((intent.color, intent.excluded), ("red", ("green",)))
        self.assertTrue(intent.learned and intent.moving)
        self.assertFalse(intent.unique)
        obs = self.camera[3]
        size = obs.info["width"], obs.info["height"]
        sightings = [targeting.centers(jpeg, size, intent.color, agent.hue_mask, agent.component_boxes)
                     for _, jpeg in obs.frames]
        times = [round(t * obs.info["fps"]) for t, _ in obs.frames]
        fits = targeting.tracks(sightings, times, obs.info["grid_frames"], size, moving=True)
        self.assertGreater(sum(len(track) == 1 for _, track in fits), 1)

    def test_different_rewards_and_hazards(self):
        expected = replies(self.packets())
        self.assertEqual(expected[-1][0], "click")
        for controls, goal in (
            ("Click a wisp to shoot.", "Score by hitting moving red wisps. Avoid green snares."),
            ("Left-click to fire.", "Let green wisps pass. Every drifting red wisp you hit earns a point."),
            ("Left-click a plume to shoot. A green hit locks your gun.",
             "Hit rolling red plumes for points. Each red hit earns a point. Ignore green ones."),
            ("Use the left mouse button to fire.", "Catch floating red comets. Avoid green comets."),
        ):
            with self.subTest(controls=controls, goal=goal):
                self.assertEqual(replies(self.packets(controls, goal)), expected)

    def test_novel_activity_and_control(self):
        expected = replies(self.packets())
        for start in ("Click the white Play icon to start your vigil",
                      "To begin your expedition, tap the right-facing Play triangle",
                      "Use the primary mouse button to click the white Play arrow facing right"):
            with self.subTest(start=start):
                self.assertEqual(replies(self.packets(start=start)), expected)

    def test_singular_target_abstains_on_separate_tracks(self):
        for command, goal in (
            ("Left-click a wisp to shoot.", "Hit the drifting red wisp. Avoid green ones."),
            ("Click the red wisp to shoot.", "Hit moving red wisps. Avoid green ones."),
            ("Left-click the moving red target.", "Hit the red target. Ignore the green targets."),
        ):
            with self.subTest(command=command):
                self.assertEqual(replies(self.packets(command, goal)), [self.launch] + [SKIP] * 3)

    def test_conflicting_reward_or_target(self):
        command = "Click a wisp to shoot. A green hit locks your gun."
        for goal in ("Hit moving green wisps for points.",
                     "Hit moving red wisps. Avoid red ones.",
                     "Hit moving red wisps. Each green hit earns one point.",
                     "Hit moving red wisps. Shoot blue wisps.",
                     "Hit moving red or blue wisps.",
                     "Hit moving red kites. Avoid green ones."):
            with self.subTest(goal=goal):
                self.assertEqual(replies(self.packets(command, goal)), [self.launch] + [SKIP] * 3)

    def test_competing_or_delayed_control(self):
        for start in ("Press Enter to start. " + self.start, self.start + " only when lit",
                      "Wait for the bell. " + self.start, "Only when ready, " + self.start,
                      "Do not " + self.start, "Right-" + self.start, "Double-" + self.start,
                      "Click the white Play symbol to start the tutorial",
                      "Click the white Play symbol to begin your shift after the bell"):
            with self.subTest(start=start):
                self.assertEqual(replies(self.packets(start=start)[:1]), [SKIP])

    def test_four_fresh_released_images_required(self):
        for case in ("three", "gap", "duplicate", "reordered", "still", "held", "pending", "failed"):
            with self.subTest(case=case):
                packets = self.packets()
                obs = packets[-1]
                if case == "three":
                    obs.frames.pop(0)
                elif case == "gap":
                    obs.frames.pop(1)
                elif case == "duplicate":
                    obs.frames[0] = obs.frames[1]
                elif case == "reordered":
                    obs.frames[:2] = obs.frames[1::-1]
                elif case == "still":
                    obs.frames = [(t, obs.image) for t, _ in obs.frames]
                elif case == "held":
                    obs.held["buttons"] = ["left"]
                elif case == "pending":
                    obs.program_left_s = 0.2
                else:
                    packets[1].last_action["ok"] = False
                self.assertEqual(replies(packets), [self.launch] + [SKIP] * 3)

    def test_hazard_path_and_ambiguous_tracks(self):
        # The larger track crosses a hazard during the application window.
        # A second, independent track is eligible only for a plural objective.
        times = tuple(range(4))
        sights = [[(80 + t, 60, 20), (160 + t, 60, 14)] for t in times]
        danger = [[(55 + 5 * t, 60, 12)] for t in times]
        for unique in (True, False):
            point = targeting.intercept(sights, times, 4, (320, 200), [danger], moving=True, unique=unique)
            self.assertEqual(point, None if unique else (167, 60))
        # Lost hazards and ambiguous intermediate matches both block a shot.
        danger[-1] = []
        self.assertIsNone(targeting.intercept(sights, times, 4, (320, 200), [danger], moving=True))
        sights[1] += [(82, 60, 20), (162, 60, 14)]
        self.assertIsNone(targeting.intercept(sights, times, 4, (320, 200), moving=True))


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
                       init_globals=dict(args=args, agent=agent, Observation=Observation,
                                         tools=tools, validate=validate))
    observations, replies = helpers["observations"], helpers["replies"]
    result = unittest.main(argv=["aim"], verbosity=2, exit=False).result
    if not result.wasSuccessful() or result.testsRun != 10 or result.skipped:
        sys.exit(1)
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "directed.py", "targeting.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=True), indent=2), file=stream)
