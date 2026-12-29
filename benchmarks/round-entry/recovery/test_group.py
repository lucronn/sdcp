"""Check a moving target class against the opening and the next camera interval."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import unittest

from PIL import Image


def opening(role, count):
    folder = args.lab / "pairs" / ("aim-" + role)

    def jpeg(key):
        data = (folder / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(data).hexdigest() == key
        return data

    pictures = json.loads((folder / "pictures.json").read_text())
    requests = (folder / "camera-requests.jsonl").read_text().splitlines()
    observations = []
    for index in range(count):
        pic, request = pictures[index], json.loads(requests[index])
        assert pic["frame"] == request["frame"] == 4 * (index + 1) and not request["history"]
        frames = [(t, jpeg(key)) for t, key in pic["recent"]]
        assert frames[-1][1] == jpeg(pic["image"])
        observations.append(Observation(frame=pic["frame"], elapsed_s=pic["seconds"],
                                        image=frames[-1][1], frames=frames,
                                        held=pic["held"], **request["fields"]))
    return observations


def replies(observations):
    player = agent.Agent()
    return [player.step(obs, tools(obs.info["width"], obs.info["height"])) for obs in observations]


class MovingClass(unittest.TestCase):
    def test_start_and_hit(self):
        frames = opening("trial", 5)
        actions = replies(frames[:4])
        self.assertEqual([a.tool for a in actions], ["click", "skip", "skip", "click"])
        shot = actions[-1].params
        # These are the original no-shot cameras. Check the effect location
        # against the next captured position, independently of the detector.
        with Image.open(BytesIO(frames[4].image)) as image:
            red, green, blue = image.getpixel((shot["x"], shot["y"]))
            self.assertGreater(red, max(green, blue) + 70)

    def test_penalty_color_retained(self):
        player = agent.Agent()
        player.step(opening("trial", 1)[0], tools(640, 400))
        command = player.unfamiliar.pointer_start.controls
        _, goal = player.unfamiliar.brief
        self.assertTrue(command)
        binding = targeting.target_intent(command, goal, agent.COLOR_NAME)
        self.assertEqual((binding.color, binding.excluded, binding.moving, binding.unique),
                         ("red", ("green",), True, False))

    def test_different_colors_and_nouns(self):
        command = "left click the floating blue objects and avoid the yellow ones"
        goal = "tag as many floating blue lanterns as possible. yellow lanterns disable your shots"
        gesture, rule = agent.pointer_phrases(command, goal)
        self.assertEqual(targeting.target_colors(gesture, rule, agent.COLOR_NAME), ("blue", "yellow"))

    def test_wrong_or_conditional_instructions(self):
        info = opening("trial", 1)[0].info
        command = info["controls"].split(". ")[1].lower().rstrip(".")
        goal = info["description"].lower()
        for gesture, rule in (
            (command.replace("red", "blue"), goal),
            (command.replace("green", "red"), goal),
            (command.replace("targets", "lanterns"), goal),
            (command.replace("left-click", "right-click"), goal),
            (command, goal.replace("green", "yellow")),
            (command, goal.replace("green buoys", "green flags")),
            (command, goal.replace("hit as", "only when lit, hit as")),
            (command, goal + " wait until the bell."),
        ):
            with self.subTest(gesture=gesture, goal=rule):
                self.assertIsNone(agent.shot_roles(gesture.removeprefix("then "), rule.rstrip(".")))

    def test_failed_start_receipt(self):
        frames = opening("trial", 5)
        frames[1].last_action["ok"] = False
        self.assertTrue(all(a.tool == "skip" for a in replies(frames)[1:]))

    def test_duplicate_camera(self):
        frames = opening("trial", 4)
        frames[3].frames = frames[2].frames
        self.assertEqual(replies(frames)[-1].tool, "skip")

    def test_static_scene(self):
        frames = opening("trial", 4)
        last = frames[-1]
        last.frames = [(time, last.image) for time, _ in last.frames]
        self.assertEqual(replies(frames)[-1].tool, "skip")

    def test_held_input(self):
        frames = opening("trial", 4)
        frames[-1].held["buttons"] = ["left"]
        self.assertEqual(replies(frames)[-1].tool, "skip")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("modules", "kit", "lab", "output"):
        cli.add_argument(name, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    import targeting
    from gga.protocol import Observation, tools

    result = unittest.main(argv=["shot"], verbosity=2, exit=False).result
    if not result.wasSuccessful() or result.testsRun != 8 or result.skipped:
        sys.exit(1)
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "directed.py", "targeting.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=True), indent=2), file=stream)
