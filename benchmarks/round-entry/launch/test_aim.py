"""Check photographed Play, the first free shot window and its later pixels."""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

from PIL import Image


def observations(role, count):
    folder = args.lab / "pairs" / ("aim-" + role)

    def jpeg(key):
        data = (folder / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(data).hexdigest() == key
        return data

    requests = (folder / "camera-requests.jsonl").read_text().splitlines()
    pictures = json.loads((folder / "pictures.json").read_bytes())
    for index in range(count):
        request, pic = json.loads(requests[index]), pictures[index]
        assert request["frame"] == pic["frame"] == 4 * (index + 1) and not request["history"]
        frames = [(t, jpeg(key)) for t, key in pic["recent"]]
        assert len(frames) == 4 and frames[-1][1] == jpeg(pic["image"])
        yield Observation(frame=pic["frame"], elapsed_s=pic["seconds"], frames=frames,
                          image=frames[-1][1], held=pic["held"], **request["fields"])


def replies(packets):
    player = agent.Agent()
    actions = []
    for obs in packets:
        size = obs.info["width"], obs.info["height"]
        response = player.step(obs, tools(*size))
        actions.append((response.tool, validate(response.tool, response.params, *size)))
    return actions


SKIP = "skip", {}


class PlayAndAim(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.camera = list(observations("proof", 7))
        cls.original = list(observations("trial", 3))
        cls.controls = cls.camera[0].info["controls"]
        cls.goal = cls.camera[0].info["description"]
        cls.start, _, cls.play = cls.controls.partition(". ")
        x, y = cls.camera[1].held["pointer"]
        cls.launch = "click", {"x": x, "y": y}

    def packets(self, controls=None, goal=None):
        sequence = deepcopy(self.camera[:5])
        for obs in sequence:
            obs.info.update(controls=controls or self.controls, description=goal or self.goal)
        return sequence

    def test_original_stall_and_missing_receipt(self):
        self.assertEqual(self.camera[0].image, self.original[0].image)
        self.assertEqual(replies(deepcopy(self.original)), [self.launch, SKIP, SKIP])

    def test_shot_at_application(self):
        # The recorded control held the mouse on frame 16 for its own shot.
        # Use its next free interval, and check our new aim against later frames.
        self.assertEqual(self.camera[3].held["buttons"], ["left"])
        *earlier, (tool, point) = replies(self.packets())
        self.assertEqual(earlier, [self.launch, SKIP, SKIP, SKIP])
        self.assertEqual(tool, "click")
        obs = self.camera[4]
        sdk = Inputs(SimpleNamespace(viewport=(obs.info["width"], obs.info["height"])))
        first = obs.frame + obs.info["grid_frames"]
        starts, end, _ = schedule(sdk.steps(tool, point), first, set(), set())
        pixels = [self.camera[5].frames[-1], *self.camera[6].frames[:2]]
        self.assertEqual([round(t * obs.info["fps"]) for t, _ in pixels], list(range(starts[0], end + 1)))
        for _, data in pixels:
            with Image.open(BytesIO(data)) as image:
                red, green, blue = image.getpixel((point["x"], point["y"]))
                self.assertGreater(red, max(green, blue) + 45)

    def test_motion_phrasing_and_reordered_penalty(self):
        expected = replies(self.packets())
        for play, goal in (
            ("Click the red gems as they slide past. Avoid the green gems.",
             "Collect the red gems as they pass. A green gem costs a point."),
            ("Left-click moving red stars and avoid green stars.",
             "A green star costs a point. Collect red stars flying past."),
            ("Left-click the red birds. Avoid green birds.",
             "Catch red birds that glide by. A green bird breaks your streak."),
        ):
            with self.subTest(play=play):
                self.assertEqual(replies(self.packets(self.start + ". " + play, goal)), expected)

    def test_symbol_purpose_in_either_field(self):
        expected = replies(self.packets())
        for start in ("To get the targets moving, click the white right-facing play symbol.",
                      "Click the white triangle pointing right to set the targets in motion.",
                      "Click the white play icon to begin the chase."):
            for controls, goal in ((start + " " + self.play, self.goal),
                                   (self.play, start + " " + self.goal)):
                with self.subTest(controls=controls, goal=goal):
                    self.assertEqual(replies(self.packets(controls, goal)), expected)

    def test_clear_start_with_unresolved_shot(self):
        for goal in (self.goal.replace("red", "red or blue"), self.goal.replace("red", "green"),
                     self.goal.replace("green", "red"), self.goal.replace("green lantern", "green dart"),
                     self.goal.replace("Each one", "Each green hit"), self.goal + " Never click red lanterns."):
            with self.subTest(goal=goal):
                self.assertEqual(replies(self.packets(goal=goal)), [self.launch] + [SKIP] * 4)

    def test_exclusion_and_motion_preserved(self):
        controls, goal = agent.pointer_phrases(self.play.lower(), self.goal.lower())
        intent = target_intent(controls, goal, agent.COLOR_NAME)
        self.assertEqual((intent.color, intent.excluded, intent.moving), ("red", ("green",), True))

    def test_blocked_and_competing_launch(self):
        for prefix in ("Press Enter to start. ", "Only if the light turns green, ", "Do not ",
                       "Click the Play button to start. ", "When ready, ", "Double-", "Right-"):
            with self.subTest(prefix=prefix):
                self.assertEqual(replies(self.packets(prefix + self.controls)[:1]), [SKIP])
        for restriction in ("Play is disabled.", "The host will launch.", "Wait for your turn.",
                            "The range is closed.", "Never click the white triangle.",
                            "Only click Play after the signal.", "The game is not ready."):
            with self.subTest(restriction=restriction):
                self.assertEqual(replies(self.packets(goal=self.goal + " " + restriction)[:1]), [SKIP])

    def test_launch_requires_current_symbol(self):
        # A contiguous pair is enough to confirm a still pointer opening.
        first = self.packets()[0]
        first.frames = first.frames[-2:]
        self.assertEqual(replies([first]), [self.launch])
        for case in ("single", "gap", "stale", "gone"):
            with self.subTest(case=case):
                first = self.packets()[0]
                if case == "single":
                    first.frames = first.frames[-1:]
                elif case == "gap":
                    first.frames.pop(1)
                elif case == "stale":
                    first.frames[0] = first.frames[-1]
                else:
                    first.image = self.camera[-1].image
                    first.frames = [(t, first.image) for t, _ in first.frames]
                self.assertEqual(replies([first]), [SKIP])

    def test_failed_or_stale_receipt(self):
        for changes in ({"ok": False}, {"run_frame": 4}, {"tool": "skip"}):
            with self.subTest(changes=changes):
                packets = self.packets()
                packets[1].last_action.update(changes)
                self.assertEqual(replies(packets), [self.launch] + [SKIP] * 4)

    def test_incomplete_motion_or_held_input(self):
        for case in ("missing", "static", "stale", "held"):
            with self.subTest(case=case):
                packets = self.packets()
                last = packets[-1]
                if case == "missing":
                    last.frames = last.frames[-1:]
                elif case == "static":
                    last.frames = [(t, last.image) for t, _ in last.frames]
                elif case == "stale":
                    last.frames = packets[-2].frames
                else:
                    last.held["buttons"] = ["left"]
                self.assertEqual(replies(packets), [self.launch] + [SKIP] * 4)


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
    from targeting import target_intent

    result = unittest.main(argv=["aim"], verbosity=2, exit=False).result
    if not result.wasSuccessful() or result.testsRun != 10 or result.skipped:
        sys.exit(1)
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "directed.py", "targeting.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=True), indent=2), file=stream)
