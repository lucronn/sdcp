"""Exercise adjacent exchanges through Agent.step on generated JPEG grids."""
from argparse import ArgumentParser
from io import BytesIO
from pathlib import Path
from random import Random
import sys
import unittest

from PIL import Image, ImageDraw


CONTROLS = "Drag a stone onto an adjacent stone, or click both in turn to swap."
GOAL = "Make a horizontal or vertical run of three or more identical stones."
COLORS = ("#f35475", "#37caa6", "#4c83ed", "#f7be32", "#bd65ec")
SIZE = (478, 362)


def picture(board, pitch, origin, *, hole=None, changed_shape=None, oval=None):
    image = Image.new("RGB", SIZE, "#181927")
    draw = ImageDraw.Draw(image)
    radius = round(.39 * pitch)
    for row, line in enumerate(board):
        for col, tile in enumerate(line):
            if (row, col) == hole:
                continue
            x, y = origin[0] + pitch * col, origin[1] + pitch * row
            if (row, col) == changed_shape:
                draw.rectangle((x-radius, y-radius, x+radius, y+radius), fill=COLORS[tile])
                continue
            if tile == oval:
                half = round(.74 * radius)
                draw.ellipse((x-half, y-radius, x+half, y+radius), fill=COLORS[tile])
                continue
            draw.polygon(((x, y-radius), (x+radius, y), (x, y+radius), (x-radius, y)),
                         fill=COLORS[tile])
            draw.polygon(((x-radius, y), (x, y-radius), (x+radius, y)),
                         fill=tuple(min(255, channel+52) for channel in image.getpixel((x, y))))
            draw.ellipse((x-6, y-5, x-2, y-1), fill="white")
    out = BytesIO()
    image.save(out, "JPEG", quality=83)
    return out.getvalue()


def lines(board):
    """Count cells covered by triples, independently of the player's run search."""
    cells = set()
    for r, row in enumerate(board):
        for c, tile in enumerate(row):
            if c >= 2 and tile == row[c-1] == row[c-2]:
                cells.update((r, c-i) for i in range(3))
            if r >= 2 and tile == board[r-1][c] == board[r-2][c]:
                cells.update((r-i, c) for i in range(3))
    return len(cells)


def scores(board):
    results = {}
    for r, row in enumerate(board):
        for c in range(len(row)):
            for v, u in ((r+1, c), (r, c+1)):
                if v < len(board) and u < len(row):
                    copy = [line[:] for line in board]
                    copy[r][c], copy[v][u] = copy[v][u], copy[r][c]
                    results[(r, c), (v, u)] = lines(copy)
    return results


def sample(width=6, height=5):
    rng = Random(width * 100 + height)
    for _ in range(500):
        board = [[rng.randrange(len(COLORS)) for _ in range(width)] for _ in range(height)]
        if not lines(board) and max(scores(board).values()):
            return board
    raise AssertionError("No playable sample")


def request(data, controls=CONTROLS, goal=GOAL, *, tick=4, previous=None):
    receipt = (dict(tool=previous, ok=True, frame=tick, run_frame=tick-3, received_frame=tick-3)
               if previous else {})
    return Observation(data, tick/20, frame=tick, frames=[(i/20, data) for i in range(tick-3, tick+1)],
                       held=dict(buttons=[], keys=[], pointer=None), last_action=receipt,
                       info=dict(controls=controls, description=goal, fps=20, grid_frames=4,
                                 max_steps=200, width=SIZE[0], height=SIZE[1], remaining_s=20))


def play(obs):
    reply = Agent().step(obs, tools(*SIZE))
    validate(reply.tool, reply.params, *SIZE)
    return reply


class Exchange(unittest.TestCase):
    def test_facet_matches(self):
        alternatives = (
            CONTROLS,
            "Click two neighboring gems or drag one onto the other to exchange them.",
            "Drag a gem to its neighbour to swap places. Alternatively, tap the two gems.",
        )
        for width, height, pitch, origin, controls in (
            (5, 7, 40, (84, 45), alternatives[0]),
            (7, 4, 52, (60, 94), alternatives[1]),
            (6, 5, 46, (127, 49), alternatives[2]),
        ):
            with self.subTest(controls=controls):
                board = sample(width, height)
                goal = GOAL if "stone" in controls else "Line up 3 matching gems in a row or column."
                result = play(request(picture(board, pitch, origin), controls, goal))
                self.assertEqual(result.tool, "drag")
                move = []
                for suffix in ("", "2"):
                    x, y = result.params["x"+suffix], result.params["y"+suffix]
                    col, row = round((x-origin[0])/pitch), round((y-origin[1])/pitch)
                    self.assertLessEqual(abs(x-origin[0]-col*pitch), 2)
                    self.assertLessEqual(abs(y-origin[1]-row*pitch), 2)
                    move.append((row, col))
                expected = scores(board)
                self.assertGreater(expected[tuple(move)], 0)
                self.assertEqual(expected[tuple(move)], max(expected.values()))

    def test_single_gestures(self):
        data = picture(sample(), 44, (73, 65))
        for verb, tool in (("Click two adjacent stones", "click"), ("Drag a stone to its neighbor", "drag")):
            result = play(request(data, verb + " to swap them.", "Make a line of three of the same color."))
            self.assertEqual(result.tool, tool)

    def test_alternate_wording(self):
        controls = "Swap edge-sharing crystals by dragging one onto the other or clicking both."
        self.assertEqual(swap_gesture(controls, "Match three crystals in a line."), "drag")
        self.assertEqual(swap_gesture("Only swap adjacent tiles by clicking each.",
                                      "Make three of a kind in a row or column."), "click")

    def test_elongated_pieces_across_boards(self):
        player = Agent()
        for turn, width in enumerate((5, 7, 6, 8, 6, 5, 8, 7)):
            board = sample(width, 5 + turn//4)
            data = picture(board, 48, (55, 65), oval=turn % len(COLORS))
            tick = 4 + turn * 12
            obs = request(data, tick=tick, previous="skip" if turn else None)
            reply = player.step(obs, tools(*SIZE))
            validate(reply.tool, reply.params, *SIZE)
            self.assertEqual(reply.tool, "drag")
            move = tuple((round((reply.params["y"+s]-65)/48), round((reply.params["x"+s]-55)/48))
                         for s in ("", "2"))
            self.assertGreater(scores(board)[move], 0)
            for wait, previous in ((4, "drag"), (8, "skip")):
                pending = request(data, tick=tick+wait, previous=previous)
                pending.held["buttons"] = ["left"]
                pending.program_left_s = (9-wait)/20
                self.assertEqual(player.step(pending, tools(*SIZE)).tool, "skip")

    def test_ambiguous_or_prohibited(self):
        data = picture(sample(), 44, (73, 65))
        for controls, goal in (
            ("Click a stone and drag to a neighbor to swap.", GOAL),
            ("Drag a stone onto its neighbor to swap or click Help.", GOAL),
            ("Click adjacent tiles or drag to swap them.", GOAL),
            ("Swap two adjacent stones.", GOAL),
            (CONTROLS + " Don’t drag.", GOAL),
            (CONTROLS + " Clicking is disabled.", GOAL),
            (CONTROLS + " Click only.", GOAL),
            (CONTROLS + " No dragging.", GOAL),
            (CONTROLS, GOAL + " Vertical only."),
            (CONTROLS, GOAL + " Never swap horizontal neighbors."),
            (CONTROLS, "Make lines of three different stones."),
            (CONTROLS, "Collect three identical stones anywhere."),
            (CONTROLS, "Make lines of exactly three identical stones."),
        ):
            with self.subTest(controls=controls, goal=goal):
                self.assertIsNone(swap_gesture(controls, goal))
                self.assertEqual(play(request(data, controls, goal)).tool, "skip")

    def test_incomplete_or_conflicting_evidence(self):
        board = sample()
        dead = [[(x+y) % 5 for x in range(6)] for y in range(5)]
        self.assertEqual(max(scores(dead).values()), 0)
        for change in ("dead", "hole", "different shape", "changing", "held", "queued"):
            with self.subTest(change=change):
                data = picture(dead if change == "dead" else board, 44, (73, 65),
                               hole=(1, 2) if change == "hole" else None,
                               changed_shape=(2, 2) if change == "different shape" else None)
                obs = request(data)
                if change == "changing":
                    obs.frames[-2] = (.15, picture(dead, 44, (73, 65)))
                elif change == "held":
                    obs.held["buttons"] = ["left"]
                elif change == "queued":
                    obs.program_left_s = .15
                self.assertEqual(play(obs).tool, "skip")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("modules", type=Path)
    cli.add_argument("kit", type=Path)
    args = cli.parse_args()
    sys.path[:0] = [str(args.modules.resolve()), str(args.kit.resolve())]
    from agent import Agent
    from gga.protocol import Observation, tools, validate
    from group_puzzle import swap_gesture

    unittest.main(argv=[sys.argv[0]], verbosity=2)
