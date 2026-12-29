"""Check the first free aim, the exclusion path and the receipt for a later shot."""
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

from PIL import Image, ImageChops, ImageDraw


SKIP = "skip", {}


class GroundedAim(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.camera = list(observations("trial", 6))
        cls.start, _, cls.play = cls.camera[0].info["controls"].partition(". ")
        cls.goal = cls.camera[0].info["description"]
        x, y = cls.camera[1].held["pointer"]
        cls.prefix = [("click", {"x": x, "y": y}), SKIP, SKIP]
        assert [obs.last_action["tool"] for obs in cls.camera[1:4]] == [a[0] for a in cls.prefix]
        assert all(obs.last_action["tool"] == "skip" for obs in cls.camera[4:])

    def packets(self, play=None, goal=None, in_goal=False):
        packets = deepcopy(self.camera[:4])
        controls, rule = play or self.play, goal or self.goal
        if in_goal:
            rule = self.start + ". " + rule
        else:
            controls = self.start + ". " + controls
        for obs in packets:
            obs.info.update(controls=controls, description=rule)
        return packets

    def first_shot(self, packets):
        player = agent.Agent()
        for index, obs in enumerate(packets):
            size = obs.info["width"], obs.info["height"]
            result = player.step(obs, tools(*size))
            action = result.tool, validate(result.tool, result.params, *size)
            if index == len(self.prefix):
                return action
            if action != self.prefix[index]:
                self.assertEqual((index, action), (0, SKIP))
                return SKIP

    def test_first_shot_at_application(self):
        tool, params = self.first_shot(self.packets())
        self.assertEqual(tool, "click")
        obs = self.camera[3]
        size = obs.info["width"], obs.info["height"]
        sdk = Inputs(SimpleNamespace(viewport=size))
        first = obs.frame + obs.info["grid_frames"]
        starts, end, _ = schedule(sdk.steps(tool, params), first, set(), set())
        # The recorded player skipped. Its later pictures test the prediction,
        # independently of whether a shot in a new run actually scores.
        later = [self.camera[4].frames[-1], *self.camera[5].frames[:2]]
        self.assertEqual([round(t * obs.info["fps"]) for t, _ in later], list(range(starts[0], end + 1)))
        x, y = params["x"], params["y"]
        for _, jpeg in later:
            with Image.open(BytesIO(jpeg)) as image:
                patch = image.crop((x - 12, y - 12, x + 13, y + 13))
                red, green, blue = patch.convert("RGB").split()
                margin = ImageChops.subtract(red, ImageChops.lighter(green, blue))
                self.assertGreater(sum(margin.histogram()[60:]), patch.width * patch.height // 2)

    def test_purpose_reward_and_penalty_independently(self):
        expected = self.first_shot(self.packets())
        self.assertEqual(expected[0], "click")
        for play in (self.play, "Click a red target."):
            for aim in ("Hit moving red targets.", "Hit moving red targets to earn two points."):
                for warning in ("Avoid green targets.", "Avoid green targets or your lens will fog."):
                    with self.subTest(play=play, aim=aim, warning=warning):
                        self.assertEqual(self.first_shot(self.packets(play, aim + " " + warning)), expected)

    def test_new_nouns_and_consequences_in_either_field(self):
        expected = self.first_shot(self.packets())
        self.assertEqual(expected[0], "click")
        for play, goal in (
            ("Click on red pelicans whenever you wish to tag them.",
             "Tag gliding red pelicans to win one point. Steer clear of green pelicans, or the lantern will dim temporarily."),
            ("Left-click a red kite to catch it.",
             "Avoid green kites because they reset your combo. Catch flying red kites for two points."),
            ("Click red lanterns to light a pip.",
             "Avoid green lanterns, which drain your fuel. Hit red lanterns as they drift by."),
            ("Click red parachutes to tag them.",
             "Ignore green parachutes or your gauge will sputter. Tag moving red parachutes for points. "
             "After every hit, another appears elsewhere."),
            ("Click each red salamander when you intend to catch it.",
             "Catch the moving red salamanders for one point each. Dodge green salamanders or lose a life."),
            ("Left-click red kites to catch them.",
             "Every drifting red kite you catch scores a point. Avoid green ones or your lens will fog."),
        ):
            for in_goal in (True, False):
                with self.subTest(play=play, in_goal=in_goal):
                    self.assertEqual(self.first_shot(self.packets(play, goal, in_goal)), expected)

    def test_exclusion_moves_across_the_shot(self):
        for wanted, avoided in (("blue", "orange"), ("orange", "blue")):
            for crossing in (False, True):
                with self.subTest(wanted=wanted, crossing=crossing):
                    packets = self.packets(
                        f"Click {wanted} pennants whenever you wish to catch them.",
                        f"Catch flying {wanted} pennants. Avoid {avoided} pennants or the gauge will stall.")
                    obs = packets[-1]
                    for index, (t, _) in enumerate(obs.frames):
                        frame = round(t * obs.info["fps"])
                        image = Image.new("RGB", (obs.info["width"], obs.info["height"]), "#202020")
                        draw = ImageDraw.Draw(image)
                        draw.circle((100 + 4 * frame, 170), 14, "#204de0")
                        draw.circle(((266 if crossing else 336) - 4 * frame, 170), 14, "#ff9000")
                        jpeg = BytesIO()
                        image.save(jpeg, "JPEG", quality=94)
                        obs.frames[index] = t, jpeg.getvalue()
                    obs.image = obs.frames[-1][1]
                    tool, params = self.first_shot(packets)
                    self.assertEqual(tool, "skip" if crossing else "click")
                    if not crossing:
                        self.assertAlmostEqual(params["x"], 180 if wanted == "blue" else 256, delta=3)

    def test_conflicting_colors_rewards_and_objects(self):
        for goal in (self.goal.replace("green", "red"), self.goal.replace("red", "blue"),
                     self.goal.replace("red", "red or blue"), self.goal.replace("green targets", "green disks"),
                     self.goal + " Each green hit earns a point.", self.goal + " Each red hit costs a point.",
                     self.goal + " Never click red targets.", self.goal + " Click blue targets."):
            with self.subTest(goal=goal):
                self.assertEqual(self.first_shot(self.packets(goal=goal)), SKIP)

    def test_warning_preserves_other_rules(self):
        for effect in ("your sonar will jam unless you hold the mouse", "click blue targets",
                       "your sonar will jam and you must click twice", "you earn two points",
                       "your sonar will jam when the signal flashes", "your red target will freeze",
                       "the blaster will jam until the lights turn off"):
            with self.subTest(effect=effect):
                goal = "Hit moving red targets. Avoid green targets or " + effect + "."
                self.assertEqual(self.first_shot(self.packets(goal=goal)), SKIP)

    def test_restricted_or_competing_gesture(self):
        for play in ("Do not " + self.play, self.play.replace("Left", "Right"), "Double-click a red target.",
                     self.play + " Right-click a green target.", "Click a red target only after the bell.",
                     "Click a red target when it lights up.", "Click red targets whenever you want to avoid them.",
                     "Click a blue target to tag it.", "Click the red target.", "Move the mouse."):
            with self.subTest(play=play):
                self.assertEqual(self.first_shot(self.packets(play)), SKIP)

    def test_missing_or_stale_launch(self):
        for change in (None, {"ok": False}, {"tool": "skip"}, {"run_frame": 4}, {"frame": 4}):
            with self.subTest(change=change):
                packets = self.packets()
                receipt = packets[1].last_action
                packets[1].last_action = receipt | change if change else {}
                self.assertEqual(self.first_shot(packets), SKIP)

    def test_current_motion_and_release(self):
        for case in ("three", "gap", "duplicate", "reordered", "stale", "still", "held", "key", "pending"):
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
                elif case == "stale":
                    obs.frames = packets[-2].frames
                elif case == "still":
                    obs.frames = [(t, obs.image) for t, _ in obs.frames]
                elif case == "held":
                    obs.held["buttons"] = ["left"]
                elif case == "key":
                    obs.held["keys"] = ["Space"]
                else:
                    obs.program_left_s = 0.1
                self.assertEqual(self.first_shot(packets), SKIP)

    def test_receipt_before_readmission(self):
        # Synthetic receipt variations exercise the state machine only.
        shot = self.first_shot(self.packets())
        self.assertEqual(shot[0], "click")
        for change in ({}, None, {"ok": False}, {"tool": "skip"}, {"run_frame": 16}, {"frame": 16}):
            with self.subTest(change=change):
                packets = deepcopy(self.camera)
                held, free = packets[4:]
                held.held["buttons"] = ["left"]
                held.held["pointer"] = free.held["pointer"] = [shot[1]["x"], shot[1]["y"]]
                held.program_left_s = 0.1
                receipt = held.last_action | {"tool": "click"}
                held.last_action = {} if change is None else receipt | change
                *prefix, later = replies(packets)
                self.assertEqual(prefix, [*self.prefix, shot, SKIP])
                self.assertEqual(later[0], "click" if change == {} else "skip")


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
