"""Check uncertain five-letter keys on tracked captions and optional recorded boards."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import unittest

from PIL import Image, ImageDraw, ImageFont


def caption(text, advance=11, height=360):
    image = Image.new("RGB", (640, 400), "#34303a")
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=12)
    left = 320 - (len(text) - 1) * advance // 2
    for index, letter in enumerate(text):
        draw.text((left + index * advance, 200), letter, anchor="mm", font=font,
                  fill="#f4f2de", stroke_width=1)
    stream = BytesIO()
    image.resize((640, height), Image.Resampling.BILINEAR).save(stream, "JPEG", quality=93)
    return stream.getvalue()


def printed_keys(jpeg):
    return [key for key in ("Space", "Enter") if key_prompt(jpeg, key)]


class Captions(unittest.TestCase):
    def test_thick_individual_letters(self):
        for key in ("Space", "Enter"):
            with self.subTest(key=key):
                self.assertEqual(printed_keys(caption(key)), [key])

    def test_status_words(self):
        for label in ("Timer", "Reset", "Pause", "Score", "Speed", "Stage", "Press"):
            with self.subTest(label=label):
                self.assertEqual(printed_keys(caption(label)), [])

    def test_competing_or_incomplete_caption(self):
        for text in ("Enter or Space", "Space or Enter", "Space  Enter", "Enter or Return", "Space or ???"):
            for advance, height in ((11, 360), (13, 320)):
                with self.subTest(text=text, advance=advance):
                    self.assertEqual(printed_keys(caption(text, advance, height)), [])


def requests(role, count):
    folder = args.camera_lab / "pairs" / f"columns-{role}"

    def image(key):
        jpeg = (folder / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(jpeg).hexdigest() == key
        return jpeg

    packets = (folder / "camera-requests.jsonl").read_text().splitlines()
    pictures = json.loads((folder / "pictures.json").read_text())
    for index in range(count):
        request, picture = json.loads(packets[index]), pictures[index]
        assert request["frame"] == picture["frame"] == 4 * (index + 1) and not request["history"]
        frames = [(t, image(key)) for t, key in picture["recent"]]
        yield Observation(frame=picture["frame"], elapsed_s=picture["seconds"], held=picture["held"],
                          image=image(picture["image"]), frames=frames, **request["fields"])


class RecordedBoard(unittest.TestCase):
    def test_preview_requires_key(self):
        first = next(requests("trial", 1))
        self.assertEqual(printed_keys(first.image), ["Enter"])
        reply = Agent().step(first, tools(640, 400))
        self.assertEqual((reply.tool, reply.params), ("press_key", {"key": "Enter"}))

    def test_released_board_after_key(self):
        player = Agent()
        actions = []
        for obs in requests("proof", 3):
            reply = player.step(obs, tools(640, 400))
            actions.append((reply.tool, validate(reply.tool, reply.params, 640, 400)))
        self.assertEqual(actions[:2], [("press_key", {"key": "Enter"}), ("skip", {})])
        self.assertEqual(actions[2][0], "click")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("modules", type=Path)
    cli.add_argument("kit", type=Path)
    cli.add_argument("camera_lab", type=Path, nargs="?")
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules.resolve()), str(args.kit.resolve())]
    from agent import Agent, key_prompt
    from gga.protocol import Observation, tools, validate

    classes = ["Captions", "RecordedBoard"] if args.camera_lab else ["Captions"]
    result = unittest.main(argv=["confidence", *classes], verbosity=2, exit=False).result
    if not result.wasSuccessful() or result.testsRun != (5 if args.camera_lab else 3) or result.skipped:
        sys.exit(1)
    pins = {"agent.py": sha256((args.modules / "agent.py").read_bytes()).hexdigest()}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=True), indent=2), file=stream)
