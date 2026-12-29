"""Exercise gesture feedback and independently score legal swaps on occupied grids."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
from random import Random
import sys
import unittest


def runs(board, width):
    cells = set()
    for i, color in enumerate(board):
        for stride in (1, width):
            if stride == 1 and i % width + 2 >= width:
                continue
            end = i + 2 * stride
            if end < len(board) and color == board[i + stride] == board[end]:
                cells.update((i, i + stride, end))
    return cells


def score_all(board, width):
    scores = {}
    for i in range(len(board)):
        for j in (i + 1, i + width):
            if j >= len(board) or (j == i + 1 and not j % width):
                continue
            copy = list(board)
            copy[i], copy[j] = copy[j], copy[i]
            scores[i, j] = len(runs(copy, width))
    return scores


def feedback(player, tick, picture, previous, *, held=False, ok=True):
    obs = request("click", picture, tick,
                  ack=dict(tool=previous, ok=ok, frame=tick, run_frame=tick-3, received_frame=tick-3))
    if held:
        obs.held["buttons"] = ["left"]
    return player.step(obs, tools(432, 336))


class ExchangeChecks(unittest.TestCase):
    def test_independent_triplets(self):
        rng = Random(395)
        counts = Counter()
        for height, width in ((5, 6), (7, 5), (6, 6), (6, 9)):
            for _ in range(36):
                while True:
                    board = bytes(rng.randrange(5) for _ in range(height * width))
                    if not runs(board, width):
                        break
                scores = score_all(board, width)
                best = max(scores.values())
                move = best_exchange(board, width)
                self.assertEqual(scores[move] if move else 0, best)
                counts[best] += 1
        dead = bytes((x + y) % 5 for y in range(6) for x in range(5))
        self.assertFalse(runs(dead, 5))
        self.assertEqual(max(score_all(dead, 5).values()), 0)
        self.assertIsNone(best_exchange(dead, 5))
        self.assertGreater(counts[6], 0)
        self.assertIsNone(best_exchange(bytes(25), 5))

    def test_mixed_instructions(self):
        for text, goal in [
            ("Use the arrow keys to swap adjacent tiles.", GOAL),
            ("Click adjacent tiles or drag to swap them.", GOAL),
            ("Right click two tiles to swap.", GOAL),
            (RULES["click"], "Form groups of three colors."),
            (RULES["drag"], "Make a line of exactly three tiles of one color."),
            (RULES["drag"], "Make a line of three different colors."),
            (RULES["drag"], GOAL + " You may also play diagonally."),
            (RULES["click"], "Make lines of at least four tiles of the same color."),
            ("Click two tiles to exchange them.", "Line up three or more pieces of matching colors."),
            (RULES["click"], "Match two tiles by flipping them over."),
        ]:
            with self.subTest(text=text, goal=goal):
                self.assertIsNone(swap_gesture(text, goal))

    def test_busy_and_incomplete(self):
        for change in ("stale", "size", "held", "limit", "changing", "gap", "broken", "closing"):
            with self.subTest(change=change):
                obs = request("drag", photo())
                if change == "stale":
                    obs.frame += 4
                elif change == "size":
                    obs.info["height"] += 12
                elif change == "held":
                    obs.held["keys"] = ["a"]
                elif change == "limit":
                    obs.info["max_steps"] = 2
                elif change == "changing":
                    obs.frames[-2] = (.15, photo(highlight=(2, 0)))
                elif change == "gap":
                    obs = request("drag", photo(("00103", "21.32", *GRID[2:])))
                elif change == "closing":
                    obs.info["remaining_s"] = .4
                else:
                    obs = request("drag", b"broken")
                self.assertEqual(Agent().step(obs, tools(432, 336)).tool, "skip")

    def test_confirmation(self):
        before = photo()
        marked = photo(highlight=(2, 0))
        for ok in (True, False):
            player = Agent()
            first = player.step(request("click", before), tools(432, 336))
            self.assertEqual(first.tool, "click")
            self.assertLessEqual(abs(first.params["x"] - 212), 2)
            self.assertEqual(feedback(player, 8, before, "click", held=True, ok=ok).tool, "skip")
            self.assertEqual(feedback(player, 12, before, "skip").tool, "skip")
            other = photo(highlight=(3, 0))
            self.assertEqual(feedback(player, 16, other, "skip").tool, "skip")
            second = feedback(player, 20, marked, "skip")
            if ok:
                self.assertEqual(second.tool, "click")
                self.assertLessEqual(abs(second.params["x"] - 260), 2)
                self.assertEqual(feedback(player, 24, before, "click").tool, "skip")
                self.assertEqual(feedback(player, 28, before, "skip").tool, "skip")
            else:
                self.assertEqual(second.tool, "skip")

    def test_two_boards_and_restart(self):
        player = Agent()
        image = photo()
        for _ in range(2):
            self.assertEqual(player.step(request("drag", image), tools(432, 336)).tool, "drag")
            ack = dict(tool="drag", ok=True, frame=8, run_frame=5, received_frame=5)
            self.assertEqual(player.step(request("drag", image, 8, ack=ack), tools(432, 336)).tool, "skip")
            changed = request("drag", photo(tuple(reversed(GRID))), 12,
                              ack=dict(tool="skip", ok=True, frame=12, run_frame=9, received_frame=9))
            self.assertEqual(player.step(changed, tools(432, 336)).tool, "drag")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("build", type=Path)
    cli.add_argument("kit", type=Path)
    args = cli.parse_args()
    sys.path[:0] = [str(args.build.resolve() / "modules"), str(args.kit.resolve()),
                    str(Path(__file__).resolve().parent)]
    from agent import Agent
    from group_puzzle import best_exchange, swap_gesture
    from gga.protocol import tools
    from opening import GOAL, GRID, RULES, photo, request

    unittest.main(argv=[sys.argv[0]], verbosity=2)
