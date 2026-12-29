"""Check a launched moving-target game against its next camera interval."""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

from PIL import Image, ImageDraw


def opening():
    folder = args.lab / "pairs" / "aim-trial"

    def jpeg(key):
        data = (folder / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(data).hexdigest() == key
        return data

    requests = (folder / "camera-requests.jsonl").read_text().splitlines()
    pictures = json.loads((folder / "pictures.json").read_text())
    for i in range(6):
        req, pic = json.loads(requests[i]), pictures[i]
        assert req["frame"] == pic["frame"] == 4 * (i + 1) and not req["history"]
        frames = [(t, jpeg(key)) for t, key in pic["recent"]]
        assert len(frames) == 4 and frames[-1][1] == jpeg(pic["image"])
        yield Observation(frame=pic["frame"], elapsed_s=pic["seconds"], image=frames[-1][1],
                          frames=frames, held=pic["held"], **req["fields"])


def replies(packets):
    player = agent.Agent()
    return [player.step(obs, tools(obs.info["width"], obs.info["height"])) for obs in packets]


class MovingTargets(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.camera = list(opening())
        cls.start = cls.camera[0].info["controls"].partition(". ")[0] + ". "

    def packets(self, control=None, goal=None):
        packets = deepcopy(self.camera[:4])
        for obs in packets:
            if control is not None:
                obs.info.update(controls=self.start + control, description=goal)
        return packets

    def check_hit(self, packets):
        actions = replies(packets)
        self.assertEqual([a.tool for a in actions], ["click", "skip", "skip", "click"])
        self.assertEqual([actions[0].params[k] for k in ("x", "y")], packets[1].held["pointer"])
        shot = actions[-1]
        obs = packets[-1]
        sdk = Inputs(SimpleNamespace(viewport=(obs.info["width"], obs.info["height"])))
        sdk.check_static(shot.tool, shot.params)
        steps = sdk.steps(shot.tool, shot.params)
        first = obs.frame + obs.info["grid_frames"]
        starts, end, _ = schedule(steps, first, set(), set())
        self.assertEqual((starts[0], end), (20, 22))
        # These later images come from the original run, which never fired.
        # Independently verify the predicted point from press through release.
        for t, jpeg in [self.camera[4].frames[-1], *self.camera[5].frames[:2]]:
            self.assertIn(round(t * obs.info["fps"]), range(starts[0], end + 1))
            with Image.open(BytesIO(jpeg)) as picture:
                red, green, blue = picture.getpixel((shot.params["x"], shot.params["y"]))
                self.assertGreater(red, max(green, blue) + 70)
        return shot.params

    def test_original_launch_and_shot(self):
        self.check_hit(self.packets())

    def test_reordered_equivalent_instructions(self):
        expected = self.check_hit(self.packets())
        for control, goal in (
            ("Left-click the red pebbles drifting over the lake.",
             "Never click the green ones. One point for every red catch. Catch red pebbles."),
            ("Then left-click the red stones.",
             "Tag red stones that drift across the pond. Green stones cost one point."),
            ("Click the red beads to catch them.",
             "Each red catch gives one point. The red beads drift over the pool. "
             "The air is cold. Do not click green beads."),
            ("Left-click bright moving red kites.",
             "Hitting green kites resets your streak. Tag each red kite."),
            ("Click on the red moths.",
             "Catch as many red moths flying through the trees as possible and ignore green moths."),
        ):
            with self.subTest(control=control, goal=goal):
                self.assertEqual(self.check_hit(self.packets(control, goal)), expected)

    def test_exclusion_on_a_crossing_path(self):
        # Replace just the live interval. The two tracks are still separate
        # on frame 16, but can collide by the time the press arrives.
        for wanted, forbidden in (("blue", "orange"), ("orange", "blue")):
            for crossing in (False, True):
                with self.subTest(wanted=wanted, crossing=crossing):
                    packets = self.packets(
                        f"Left-click {wanted} comets.",
                        f"Avoid {forbidden} comets. Catch {wanted} comets gliding across the sky.")
                    obs = packets[-1]
                    for i, (t, _) in enumerate(obs.frames):
                        frame = round(t * obs.info["fps"])
                        image = Image.new("RGB", (obs.info["width"], obs.info["height"]), "#202020")
                        draw = ImageDraw.Draw(image)
                        draw.circle((100 + 4 * frame, 170), 14, "#204de0")
                        draw.circle(((266 if crossing else 336) - 4 * frame, 170), 14, "#ff9000")
                        encoded = BytesIO()
                        image.save(encoded, "JPEG", quality=94)
                        obs.frames[i] = t, encoded.getvalue()
                    obs.image = obs.frames[-1][1]
                    actions = replies(packets)
                    self.assertEqual([a.tool for a in actions[:3]], ["click", "skip", "skip"])
                    self.assertEqual(actions[-1].tool, "skip" if crossing else "click")
                    if not crossing:
                        self.assertAlmostEqual(actions[-1].params["x"], 180 if wanted == "blue" else 256, delta=3)

    def check_abstains(self, control, goal):
        self.assertIsNone(agent.shot_roles(control, goal))
        actions = replies(self.packets(control, goal))
        self.assertEqual([a.tool for a in actions[1:]], ["skip"] * 3)

    def test_ambiguous_and_conflicting_colors_or_objects(self):
        control = "left-click moving red charms to catch them"
        goal = "catch red charms drifting over the hills. each red hit earns one point. avoid green charms"
        for other in (goal.replace("red charms", "blue charms"), goal.replace("green", "red"),
                      goal.replace("green", "green or blue"), goal.replace("green charms", "green flags"),
                      goal.replace("red hit", "green hit"), goal.replace("earns", "costs"),
                      goal + ". catch blue charms", goal + ". hitting red charms costs a point"):
            with self.subTest(goal=other):
                self.check_abstains(control, other)
        self.check_abstains(control.replace("red", "red or blue"), goal)

    def test_prohibitions_and_conditions(self):
        control = "left-click moving red charms"
        goal = "catch red charms drifting over the hills. avoid green charms"
        for other in ("never " + control, "if ready, " + control, control.replace("left", "right"),
                      control + " only after the signal"):
            with self.subTest(control=other):
                self.check_abstains(other, goal)
        for other in ("do not " + goal, goal.replace("avoid", "do not avoid"),
                      goal + ". wait for the bell", goal + ". the controls are locked",
                      goal + ". only click when lit", goal + ". never click red charms"):
            with self.subTest(goal=other):
                self.check_abstains(control, other)

    def test_motion_and_tally_are_not_commands(self):
        self.check_abstains("left-click to shoot",
                            "red flags drift across the sky. each red hit earns one point. avoid green flags")
        self.check_abstains("move the mouse", "catch drifting red flags. clicking green flags costs one point")
        self.check_abstains("left-click red flags", "catch red flags. avoid moving green flags")
        self.check_abstains("left-click red flags", "catch red flags. green flags drift. avoid green flags")

    def test_requires_acknowledged_start_and_release(self):
        for case in ("failed", "old", "button", "key"):
            with self.subTest(case=case):
                packets = self.packets()
                if case == "failed":
                    packets[1].last_action["ok"] = False
                elif case == "old":
                    packets[1].last_action["run_frame"] = packets[0].frame
                elif case == "button":
                    packets[-1].held["buttons"] = ["left"]
                else:
                    packets[-1].held["keys"] = ["Space"]
                self.assertEqual([a.tool for a in replies(packets)], ["click", "skip", "skip", "skip"])

    def test_requires_current_moving_target(self):
        for case in ("static", "stale", "missing", "wrong color"):
            with self.subTest(case=case):
                packets = self.packets()
                obs = packets[-1]
                if case == "static":
                    obs.frames = [(t, obs.image) for t, _ in obs.frames]
                elif case == "stale":
                    obs.frames = packets[-2].frames
                elif case == "missing":
                    obs.frames = obs.frames[-1:]
                else:
                    for packet in packets:
                        for key in ("controls", "description"):
                            packet.info[key] = packet.info[key].replace("red", "purple")
                self.assertEqual([a.tool for a in replies(packets)], ["click", "skip", "skip", "skip"])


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
    from gga.protocol import Observation, tools

    result = unittest.main(argv=["aim"], verbosity=2, exit=False).result
    if not result.wasSuccessful() or result.testsRun != 8 or result.skipped:
        sys.exit(1)
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "directed.py", "targeting.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=True), indent=2), file=stream)
