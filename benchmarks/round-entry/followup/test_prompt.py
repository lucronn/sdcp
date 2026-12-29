"""Check opening signs and symbols through the notebook's ordinary SDK entry point."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import unittest

from PIL import Image, ImageDraw, ImageFont


SKIP = ("skip", {})
CLICK = "Give it a click to get started."


def reply(image, command):
    stream = BytesIO()
    image.save(stream, "JPEG", quality=93)
    jpeg = stream.getvalue()
    width, height = image.size
    obs = Observation(
        frame=4, elapsed_s=.2, image=jpeg,
        frames=[(i / 20, jpeg) for i in range(1, 5)],
        info=dict(width=width, height=height, fps=20, grid_frames=4, remaining_s=29.8,
                  controls=command + " Left click to shoot.",
                  description="Hit the red targets. Avoid green targets."),
    )
    action = Agent().step(obs, tools(width, height))
    return action.tool, validate(action.tool, action.params, width, height)


def sign(words=(), *, inverse=False):
    paper, ink = "#152e4e", "#f6edd4"
    if inverse:
        paper, ink = ink, paper
    image = Image.new("RGB", (640, 400), paper)
    draw = ImageDraw.Draw(image)
    draw.rectangle((124, 79, 159, 98), fill=ink)
    draw.rectangle((484, 276, 563, 295), fill=ink)
    for index, word in enumerate(words):
        draw.text((350, 215 - 85 * index), word, anchor="mm",
                  fill=ink, font=ImageFont.load_default(size=28))
    return image


def icons(*symbols, color="white", outline=False):
    image = Image.new("RGB", (720, 480), "#18253b")
    draw = ImageDraw.Draw(image)
    for x, y, height in symbols:
        points = [(x, y - height // 2), (x + round(.8 * height), y), (x, y + height // 2)]
        draw.polygon(points, outline=color, fill=None if outline else color, width=9)
    return image


class PromptTests(unittest.TestCase):
    def test_light_letters_with_solid_distractors(self):
        self.assertEqual(reply(sign(["Space"]), "Tap Space to get started."),
                         ("press_key", {"key": "Space"}))

    def test_dark_letters_with_solid_distractors(self):
        self.assertEqual(reply(sign(["Enter"], inverse=True), "Tap Enter to get started."),
                         ("press_key", {"key": "Enter"}))

    def test_no_key_or_wrong_key(self):
        for key, other in (("Space", "Enter"), ("Enter", "Space")):
            for words in ([], [other]):
                self.assertEqual(reply(sign(words), f"Tap {key} to get started."), SKIP)

    def test_competing_print_remains_ambiguous(self):
        both = sign(["Space", "Enter"])
        for key in ("Space", "Enter"):
            self.assertEqual(reply(both, f"Tap {key} to get started."), SKIP)

    def test_click_inside_large_and_small_symbols(self):
        for shape in ((238, 180, 144), (414, 275, 166), (302, 262, 60)):
            with self.subTest(shape=shape):
                image = icons(shape)
                tool, point = reply(image, CLICK)
                self.assertEqual(tool, "click")
                self.assertEqual(image.getpixel((point["x"], point["y"])), (255, 255, 255))

    def test_no_choice_between_different_sized_symbols(self):
        for height in (70, 145):
            self.assertEqual(reply(icons((188, 250, 142), (452, 250, height)), CLICK), SKIP)

    def test_reject_other_shapes_and_colors(self):
        shape = (252, 250, 144)
        for image in (icons(), icons(shape, color="red"), icons(shape, outline=True),
                      icons(shape).transpose(Image.Transpose.FLIP_LEFT_RIGHT)):
            self.assertEqual(reply(image, CLICK), SKIP)


if __name__ == "__main__":
    modules, kit, output = (Path(p).resolve() for p in sys.argv[1:])
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        raise SystemExit("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(modules), str(kit)]
    from agent import Agent
    from gga.protocol import Observation, tools, validate

    result = unittest.main(argv=["prompt"], verbosity=2, exit=False).result
    if not result.wasSuccessful() or result.testsRun != 7 or result.skipped:
        sys.exit(1)
    pins = {"agent.py": sha256((modules / "agent.py").read_bytes()).hexdigest()}
    with output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=True), indent=2), file=stream)
