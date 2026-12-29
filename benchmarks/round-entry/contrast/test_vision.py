"""Check visual ambiguity independently of delivery language."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import sys
import unittest

from PIL import Image, ImageDraw


def screen(second=None, block=True, main=True, dx=0):
    image = Image.new("RGB", (640, 360), "#252525")
    draw = ImageDraw.Draw(image)
    draw.ellipse((124, 192, 164, 232), fill="#ec1623")
    if block:
        draw.rectangle((288, 80, 518, 228), fill="#1d396c")
    if main:
        draw.rectangle((375 + dx, 126, 423 + dx, 174), fill="#2064ee")
    if second is not None:
        draw.rectangle((50, 40, 96, 86), fill=second)
    output = BytesIO()
    image.save(output, format="JPEG", quality=92)
    return output.getvalue()


def resolve(jpeg, size=(640, 360)):
    return directed.locate(jpeg, size, ("red", "blue"), agent.hue_mask, agent.component_boxes)


class VisualEvidence(unittest.TestCase):
    def test_ball_on_chart(self):
        frame = packet("drag", 12, "trial")
        self.assertEqual(resolve(frame.image, (640, 400)), ((174, 266), (418, 166)))

    def test_contained_target(self):
        for dx in (-44, 0, 48):
            self.assertTrue(directed.same_pair(resolve(screen(dx=dx)), ((144, 212), (399+dx, 150))))

    def test_distractors(self):
        for color in ("#2064ee", "#16438e"):
            self.assertIsNone(resolve(screen(second=color)))
            self.assertIsNone(resolve(screen(second=color, block=False)))

    def test_no_destination(self):
        self.assertIsNone(resolve(screen(main=False)))
        self.assertIsNone(resolve(screen(), (320, 180)))

    def test_stability_and_receipt(self):
        obs = packet("drag", 12, "trial")
        obs.info.update(width=640, height=360, description="Drag the red ball to the blue square.",
                        controls="Left mouse drag")
        player = directed.DirectedDrag()

        def decide():
            return player.decide(obs, agent.COLOR_NAME, agent.hue_mask, agent.component_boxes)

        obs.image = screen()
        obs.frames = [(0.45, screen(dx=35)), (0.6, obs.image)]
        self.assertEqual(decide(), ("skip", {}))
        obs.frames[0] = 0.45, obs.image
        obs.program_left_s = 0.2
        self.assertEqual(decide(), ("skip", {}))
        obs.program_left_s = 0
        self.assertEqual(decide()[0], "drag")
        self.assertEqual(decide(), ("skip", {}))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("modules", "kit", "lab", "output"):
        cli.add_argument(name, type=lambda value: Path(value).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    import directed
    from gga.protocol import Observation

    packet = run_path(str(Path(__file__).resolve().parents[1] / "ground/test_board.py"),
                      init_globals=dict(args=args, Observation=Observation))["packet"]
    result = unittest.main(argv=["vision"], verbosity=2, exit=False).result
    successful = result.wasSuccessful() and result.testsRun == 5 and not result.skipped
    if not successful:
        raise SystemExit(1)
    hashes = {name: sha256((args.modules / name).read_bytes()).hexdigest()
              for name in ("agent.py", "directed.py", "targeting.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=hashes, tests=result.testsRun, successful=successful), indent=2), file=stream)
