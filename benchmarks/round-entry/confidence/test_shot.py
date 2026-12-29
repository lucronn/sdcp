"""Check per-object shot goals and an offline SDK replay of the first released shot."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from math import hypot
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest


CLICK = "left-click a moving red target to shoot it"
GOAL = "score a hit for each moving red target you shoot. avoid the green ones to keep your streak alive"


def opening():
    folder = args.lab / "pairs" / "aim-proof"

    def image(key):
        data = (folder / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(data).hexdigest() == key
        return data

    requests = (folder / "camera-requests.jsonl").read_text().splitlines()
    pictures = json.loads((folder / "pictures.json").read_text())
    for line, pic in zip(requests[:7], pictures[:7], strict=True):
        req = json.loads(line)
        assert req["frame"] == pic["frame"] and not req["history"]
        frames = [(t, image(key)) for t, key in pic["recent"]]
        yield Observation(image=image(pic["image"]), elapsed_s=pic["seconds"], frames=frames,
                          held=pic["held"], frame=pic["frame"], **req["fields"])


class ShotRoles(unittest.TestCase):
    def assert_roles(self, controls, goal, color, hazard):
        bound = target_intent(*agent.pointer_phrases(controls, goal), agent.COLOR_NAME)
        self.assertIsNotNone(bound)
        self.assertEqual((bound.color, bound.excluded, bound.moving), (color, (hazard,), True))

    def test_repeated_click(self):
        self.assert_roles(CLICK, GOAL + ". " + CLICK, "red", "green")
        self.assert_roles(GOAL, CLICK, "red", "green")

    def test_novel_roles(self):
        self.assert_roles("click the flying purple stars to tag them",
                          "earn a point for every purple star you tag. ignore yellow stars",
                          "purple", "yellow")
        self.assert_roles("left click a bouncing orange ball to pop it",
                          "avoid blue balls to maintain your combo. get one hit for each orange ball you pop",
                          "orange", "blue")

    def test_unresolved_roles(self):
        for change in (GOAL.replace("red", "green"), GOAL.replace("green", "red"),
                       GOAL.replace("green", "green or orange"), GOAL.replace("target", "dot"),
                       GOAL + ". hit purple dots", GOAL + ". wait until ready",
                       GOAL.replace("avoid", "only if ready, avoid"),
                       GOAL.replace("you shoot", "you spare"), GOAL + ". do not shoot"):
            with self.subTest(goal=change):
                self.assertEqual(agent.pointer_phrases(CLICK, change), (CLICK, change))
                self.assertIsNone(target_intent(CLICK, change, agent.COLOR_NAME))
        for change in ("never " + CLICK, CLICK.replace("left", "right"),
                       CLICK.replace("red", "yellow"), CLICK + " when permitted"):
            self.assertEqual(agent.pointer_phrases(change, GOAL), (change, GOAL))
            self.assertIsNone(target_intent(change, GOAL, agent.COLOR_NAME))

    def test_recorded_camera(self):
        player = agent.Agent()
        observations = list(opening())
        obs = observations[4]
        size = (obs.info["width"], obs.info["height"])
        actions = [player.step(o, tools(*size)) for o in observations[:5]]
        # The proof player has already pressed the mouse on frame 16.
        self.assertTrue(observations[3].held["buttons"])
        self.assertEqual([a.tool for a in actions], ["click", "skip", "skip", "skip", "click"])
        shot = actions[-1]
        sdk = Inputs(SimpleNamespace(viewport=size))
        sdk.check_static(shot.tool, shot.params)
        starts, end, _ = schedule(sdk.steps(shot.tool, shot.params), obs.frame + obs.info["grid_frames"],
                                  set(), set())
        self.assertEqual((starts[0], end), (24, 26))
        for _, image in (observations[5].frames[-1], *observations[6].frames[:2]):
            targets = centers(image, size, "red", agent.hue_mask, agent.component_boxes)
            hazards = centers(image, size, "green", agent.hue_mask, agent.component_boxes)
            point = shot.params["x"], shot.params["y"]
            self.assertTrue(any(hypot(point[0]-x, point[1]-y) < d/4 for x, y, d in targets))
            self.assertTrue(hazards and all(hypot(point[0]-x, point[1]-y) > d for x, y, d in hazards))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "lab", "output"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    from gga.inputs import Inputs, schedule
    from gga.protocol import Observation, tools
    from targeting import centers, target_intent

    result = unittest.main(argv=["shot"], verbosity=2, exit=False).result
    if not result.wasSuccessful() or result.testsRun != 4 or result.skipped:
        sys.exit(1)
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "targeting.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=True), indent=2), file=stream)
