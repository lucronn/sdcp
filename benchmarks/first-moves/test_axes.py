"""Check two-axis exchange wording and boards surrounded by off-grid artwork."""
from argparse import ArgumentParser
from io import BytesIO
from pathlib import Path
from runpy import run_path
import sys
import unittest

from PIL import Image, ImageDraw


GOAL = "Swap adjacent tiles to make lines of three identical tiles."
CONTROLS = "Tap both neighbors, or drag either to its neighbor."


def decorated(board, *, hole=None):
    image = Image.open(BytesIO(sample["picture"](board, 47, (131, 87), hole=hole)))
    draw = ImageDraw.Draw(image)
    for i in range(4):
        # Letters in a banner and margin can form regular rows and columns.
        x = 115 + i * 29
        y = 120 + i * 26
        draw.rectangle((x, 24, x + 18, 39), "#ffcc00")
        draw.ellipse((37, y, 57, y + 19), "#fb554d")
    stream = BytesIO()
    image.save(stream, "JPEG", quality=86)
    return stream.getvalue()


class BoardAndLabels(unittest.TestCase):
    def test_margins_and_axes(self):
        board = sample["sample"](6, 5)
        scores = sample["scores"](board)
        for phrase in ("Only horizontal and vertical swaps count.", "Rows or columns only.",
                       "Vertical/horizontal only.", "Only horizontally or vertically."):
            with self.subTest(phrase=phrase):
                photo = decorated(board)
                controls = CONTROLS + " " + phrase
                request = sample["request"](photo, controls, GOAL)
                response = sample["play"](request)
                self.assertEqual(response.tool, "drag")
                coords = response.params
                move = tuple((round((coords["y" + s] - 87) / 47), round((coords["x" + s] - 131) / 47))
                             for s in ("", "2"))
                self.assertGreater(scores[move], 0)

    def test_extra_prohibition(self):
        for restriction in ("Only vertical moves.", "Horizontal swaps only.", "Only in rows.",
                            "Never swap left.", "No dragging.", "Vertical only."):
            text = CONTROLS + " Only horizontal and vertical swaps count. " + restriction
            self.assertIsNone(swap_gesture(text, GOAL))

    def test_adjacent_directions(self):
        for goal, controls in (
            ("Make rows or columns of at least three gems of the same color.",
             "Click two neighboring gems or drag one onto the other to swap them. No diagonal swaps."),
            ("Line up three or more gems of one color, across or down.",
             "Swap a gem with the one above, below, left or right of it. Drag between them or click each in turn."),
        ):
            self.assertEqual(swap_gesture(controls, goal), "drag")
            self.assertIsNone(swap_gesture(controls + " Diagonal swaps are required.", goal))
            self.assertIsNone(swap_gesture(controls + " Do not drag.", goal))

    def test_incomplete_board(self):
        data = decorated(sample["sample"](6, 5), hole=(2, 3))
        self.assertEqual(sample["play"](sample["request"](data, CONTROLS, GOAL)).tool, "skip")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("modules", type=Path)
    cli.add_argument("kit", type=Path)
    cli.add_argument("benchmarks", type=Path)
    args = cli.parse_args()
    sys.path[:0] = [str(args.modules.resolve()), str(args.kit.resolve())]
    from agent import Agent
    from gga.protocol import Observation, tools, validate
    from group_puzzle import swap_gesture

    sample = run_path(str(args.benchmarks / "visible-controls/test_exchange.py"),
                      init_globals=dict(Observation=Observation, Agent=Agent, tools=tools, validate=validate))
    unittest.main(argv=[sys.argv[0]], verbosity=2)
