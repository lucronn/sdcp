"""Check timed targeting and color-specific penalties on a recorded launch."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from io import BytesIO
from pathlib import Path
from runpy import run_path
import sys
import unittest

from PIL import Image, ImageChops


CLICK = "left-click a blue lantern to score a hit"
WARNING = "hitting orange briefly locks your sights"
GOAL = "hit as many drifting blue lanterns as possible within 20 seconds. avoid the orange lanterns"


class PenaltyTests(unittest.TestCase):
    def test_first_shot(self):
        frames = requests("aim", "trial", 8)
        player = agent.Agent()
        start = player.step(frames[0], tools(640, 400))
        self.assertEqual(start.tool, "click")
        self.assertEqual(player.step(frames[1], tools(640, 400)).tool, "skip")
        for index in range(2, len(frames) - 2):
            action = player.step(frames[index], tools(640, 400))
            if action.tool == "skip":
                continue
            self.assertEqual(action.tool, "click")
            x, y = action.params["x"], action.params["y"]
            # Check the impact area on the expected press frame and the next camera frame.
            for image in (frames[index + 1].image, frames[index + 2].frames[0][1]):
                with Image.open(BytesIO(image)) as picture:
                    area = picture.crop((x - 8, y - 8, x + 9, y + 9))
                    red, green, blue = area.convert("RGB").split()
                    margin = ImageChops.subtract(red, ImageChops.lighter(green, blue))
                    self.assertGreater(margin.getextrema()[0], 60)
            return
        self.fail("No shot after launch")

    def test_penalty_and_timer(self):
        for warning in (WARNING, "clicking orange disables your mouse for two seconds",
                        "shooting orange temporarily jams the controls"):
            click = CLICK + ". " + warning
            intent = target_intent(*agent.pointer_phrases(click, GOAL), agent.COLOR_NAME)
            self.assertIsNotNone(intent)
            self.assertEqual((intent.color, intent.excluded, intent.moving), ("blue", ("orange",), True))

    def test_warning_must_agree(self):
        for other in ("blue", "red", "blue or orange", "only orange", "orange after a signal"):
            click = CLICK + ". " + WARNING.replace("orange", other)
            self.assertIsNone(agent.shot_roles(click, GOAL))
        click = CLICK + ". " + WARNING
        for other in (GOAL.partition(".")[0], GOAL.replace("orange lanterns", "orange flags"),
                      GOAL.replace("orange", "blue"), GOAL.replace("blue", "red"),
                      GOAL.replace("drifting ", ""), GOAL.replace("lanterns", "ones")):
            self.assertIsNone(agent.shot_roles(click, other))

    def test_restrictions_survive(self):
        click = CLICK + ". " + WARNING
        for change in ("after 20 seconds", "until the signal", "within 20 seconds if lit",
                       "in 20 seconds or wait", "in 20 seconds unless stopped"):
            self.assertIsNone(agent.shot_roles(click, GOAL.replace("within 20 seconds", change)))
        for change in ("until it turns blue", "unless lit", "if the timer expires"):
            self.assertIsNone(agent.shot_roles(f"{click} {change}", GOAL))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "lab", "output"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    from gga.protocol import Observation, tools
    from targeting import target_intent

    helpers = Path(__file__).resolve().parents[1] / "scope/test_mouse.py"
    requests = run_path(str(helpers), init_globals={"args": args, "Observation": Observation})["requests"]
    result = unittest.main(argv=["penalty"], verbosity=2, exit=False).result
    if not result.wasSuccessful() or result.testsRun != 4 or result.skipped:
        sys.exit(1)
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "targeting.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=True), indent=2), file=stream)
