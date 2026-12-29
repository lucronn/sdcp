"""A lone printed key and a full command line require different checks."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import sys
import unittest

from PIL import Image, ImageDraw


class Captions(unittest.TestCase):
    def test_lone_key_has_to_disappear(self):
        first, accepted, play, following = requests("field", "proof", 4)
        self.assertTrue(agent.key_prompt(first.image, "Enter"))
        self.assertFalse(agent.key_prompt(first.image, "Space"))
        self.assertFalse(agent.key_prompt(play.image, "Enter"))
        player = agent.Agent()
        moves = [player.step(o, tools(640, 400)) for o in (first, accepted, play, following)]
        self.assertEqual([a.tool for a in moves], ["press_key", "skip", "skip", "click"])
        self.assertEqual(moves[0].params, {"key": "Enter"})
        self.assertTrue(109 <= moves[-1].params["x"] < 529)
        self.assertTrue(97 <= moves[-1].params["y"] < 377)

    def test_missing_acknowledgement(self):
        player = agent.Agent()
        frames = requests("field", "trial", 4)
        actions = [player.step(o, tools(640, 400)) for o in frames]
        self.assertEqual([m.tool for m in actions], ["press_key", "skip", "skip", "skip"])

    def test_confirm_loaded_activity(self):
        first, receipt, live = requests("drag", "proof", 3)
        player = agent.Agent()
        for obs in (first, receipt, live):
            obs.info["description"] = obs.info["description"].replace("harbor crane", "sorting bench")
        moves = [player.step(o, tools(640, 400)) for o in (first, receipt, live)]
        self.assertEqual([a.tool for a in moves], ["press_key", "skip", "drag"])
        self.assertEqual(moves[0].params, {"key": "Space"})
        for key, expected in zip(("x", "y", "x2", "y2"), (146, 254, 475, 176)):
            self.assertAlmostEqual(moves[-1].params[key], expected, delta=2)

    def test_require_full_caption(self):
        first = requests("drag", "proof", 1)[0]
        image = Image.open(BytesIO(first.image)).convert("RGB")
        ImageDraw.Draw(image).rectangle((326, 195, 420, 242), fill=(8, 29, 42))
        out = BytesIO()
        image.save(out, "JPEG", quality=94)
        first.image = out.getvalue()
        first.frames = [(time, first.image) for time, _ in first.frames]
        self.assertTrue(agent.key_prompt(first.image, "Space"))
        self.assertEqual(agent.Agent().step(first, []).tool, "skip")

    def test_unrelated_or_restricted_key(self):
        first = requests("drag", "proof", 1)[0]
        original = first.info["description"]
        for other in (original.replace("Space", "Enter"), original.replace("red", "green"),
                      original.replace("harbor crane", "settings menu"),
                      original.replace("harbor crane", "saved game"), "Never " + original,
                      "After the tone, " + original, original + " Only release over yellow."):
            first.info["description"] = other
            self.assertEqual(agent.Agent().step(first, []).tool, "skip", other)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("modules", "kit", "lab", "output"):
        parser.add_argument(name, type=lambda p: Path(p).resolve())
    args = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    from gga.protocol import Observation, tools

    helper = Path(__file__).resolve().parents[1] / "scope/test_mouse.py"
    requests = run_path(str(helper), init_globals={"args": args, "Observation": Observation})["requests"]
    result = unittest.main(argv=["caption"], verbosity=2, exit=False).result
    if not result.wasSuccessful() or result.testsRun != 5 or result.skipped:
        sys.exit(1)
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "directed.py", "minefield.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=True), indent=2), file=stream)
