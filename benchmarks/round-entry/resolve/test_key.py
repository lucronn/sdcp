"""Resolve a faint key in a short command and reject competing readings."""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import sys
import unittest

from PIL import Image, ImageDraw, ImageFont


START = ("press_key", {"key": "Space"})
WAIT = ("skip", {})


def printed(caption):
    image = Image.new("RGB", (640, 400), "#112233")
    ImageDraw.Draw(image).text((320, 200), caption, anchor="mm",
                               fill="white", font=ImageFont.load_default(size=32))
    buf = BytesIO()
    image.save(buf, "JPEG", quality=92)
    return buf.getvalue()


class KeyTests(unittest.TestCase):
    def test_recorded_start(self):
        self.assertEqual(step(agent.Agent(), deepcopy(opening)), START)
        self.assertFalse(agent.key_prompt(opening.image, "Enter"))

    def test_render_scale(self):
        with Image.open(BytesIO(opening.image)) as image:
            for width in (480, 512, 576, 640, 704, 768, 800, 832, 896):
                with self.subTest(width=width):
                    buf = BytesIO()
                    image.resize((width, round(width * image.height / image.width))).save(
                        buf, "JPEG", quality=93)
                    self.assertTrue(agent.key_prompt(buf.getvalue(), "Space"))
                    self.assertFalse(agent.key_prompt(buf.getvalue(), "Enter"))

    def test_status_and_choices(self):
        for caption in ("Speed", "Press", "Press Speed", "Press Stage", "Press Score",
                        "Press Pause", "Space or Enter", "Press Space or Enter"):
            with self.subTest(caption=caption):
                jpeg = printed(caption)
                for key in ("Space", "Enter"):
                    self.assertFalse(agent.key_prompt(jpeg, key))

    def test_command(self):
        for key in ("Space", "Enter"):
            with self.subTest(key=key):
                jpeg = printed("Press " + key)
                self.assertTrue(agent.key_prompt(jpeg, key))
                other = "Space" if key == "Enter" else "Enter"
                self.assertFalse(agent.key_prompt(jpeg, other))

    def test_disagreement(self):
        obs = deepcopy(opening)
        obs.info["controls"] = obs.info["controls"].replace("Space", "Enter")
        self.assertEqual(step(agent.Agent(), obs), WAIT)

    def test_change_mid_observation(self):
        obs = deepcopy(opening)
        obs.frames[0] = obs.frames[0][0], printed("Press Enter")
        self.assertEqual(step(agent.Agent(), obs), WAIT)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "lab", "output"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    from gga.protocol import Observation, tools, validate

    camera = run_path(str(Path(__file__).resolve().parents[1] / "ground/test_board.py"),
                      init_globals=dict(args=args, Observation=Observation, tools=tools, validate=validate))
    packet, step = camera["packet"], camera["step"]
    opening = packet("drag", 4, "trial")
    assert "Press Space to begin." in opening.info["controls"]
    result = unittest.main(argv=["key"], verbosity=2, exit=False).result
    successful = result.wasSuccessful() and result.testsRun == 6 and not result.skipped
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "directed.py", "targeting.py", "action_receipt.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, successful=successful), indent=2), file=stream)
    if not successful:
        sys.exit(1)
