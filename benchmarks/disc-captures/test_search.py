"""Check a compiled disc_search_v1.so against a row/column minimax oracle."""
from argparse import ArgumentParser
import ctypes
from functools import lru_cache
import json
from pathlib import Path
from random import Random
from statistics import median
from time import perf_counter_ns
import unittest


OPENING = "." * 27 + "WB......BW" + "." * 27
LIMIT = 450_000
LIBRARY = Path(__file__).with_name("disc_search_v1.so")


def opponent(side):
    return "W" if side == "B" else "B"


def successors(board, side):
    """Trace eight rays on a string, without bit shifts or native helpers."""
    result = {}
    for cell, tile in enumerate(board):
        if tile != ".":
            continue
        row, col = divmod(cell, 8)
        changed = []
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if not (dy or dx):
                    continue
                y, x = row + dy, col + dx
                ray = []
                while 0 <= y < 8 and 0 <= x < 8:
                    piece = board[8 * y + x]
                    if piece == side:
                        changed.extend(ray)
                        break
                    if piece == ".":
                        break
                    ray.append(8 * y + x)
                    y += dy
                    x += dx
        if changed:
            placed = list(board)
            for index in changed + [cell]:
                placed[index] = side
            result[cell] = "".join(placed)
    return result


@lru_cache(maxsize=50_000)
def margin(board, side):
    choices = successors(board, side)
    other = opponent(side)
    if choices:
        return max(-margin(child, other) for child in choices.values())
    if successors(board, other):
        return -margin(board, other)
    return board.count(side) - board.count(other)


def masks(board, side):
    return tuple(sum(1 << i for i, tile in enumerate(board) if tile == color)
                 for color in (side, opponent(side)))


def planner(path):
    native = ctypes.CDLL(str(path.resolve())).sdcp_disc_choice_v1
    native.argtypes = (ctypes.c_uint64, ctypes.c_uint64, ctypes.c_uint,
                       ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_uint))
    native.restype = ctypes.c_uint64

    def run(own, other, budget=LIMIT):
        depth = ctypes.c_int(-1)
        nodes = ctypes.c_uint()
        move = native(own, other, budget, ctypes.byref(depth), ctypes.byref(nodes))
        return move, depth.value, nodes.value

    return run


class DiscSearch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.run_search = staticmethod(planner(LIBRARY))

    def test_no_action(self):
        for own, other, budget in ((1, 1, LIMIT), (1, 2, 0), (1, 0, LIMIT)):
            self.assertEqual(self.run_search(own, other, budget), (0, 0, 0))

    def test_interrupted_search_keeps_the_last_completed_move(self):
        board = successors(OPENING, "B")[19]
        own, other = masks(board, "W")
        legal = {1 << i for i in successors(board, "W")}
        completed = {}
        for budget in [*range(1, 65), 512, 5000, LIMIT]:
            result = self.run_search(own, other, budget)
            move, depth, nodes = result
            self.assertEqual(result, self.run_search(own, other, budget))
            self.assertIn(move, legal)
            self.assertEqual(nodes, budget)
            self.assertEqual(move, completed.setdefault(depth, move))
        self.assertTrue({0, 1, 2} <= completed.keys())
        self.assertGreater(depth, 8)

    def check_exact(self, board, side):
        choices = successors(board, side)
        move, depth, nodes = self.run_search(*masks(board, side))
        self.assertIn(move, {1 << i for i in choices})
        self.assertEqual(depth, board.count("."))
        self.assertGreater(nodes, 0)
        self.assertLessEqual(nodes, LIMIT)
        after = choices[move.bit_length() - 1]
        self.assertEqual(-margin(after, opponent(side)), margin(board, side))

    def test_forced_pass_and_unfilled_terminal(self):
        board = "BW.BW.B." + "B" * 56
        child = successors(board, "B")[2]
        self.assertFalse(successors(child, "W"))
        self.assertEqual(self.run_search(*masks(child, "W")), (0, 0, 0))
        self.assertEqual(margin(board, "B"), 63)
        self.check_exact(board, "B")

    def test_independent_endings(self):
        # The first position from fixed-depth/lookahead/mac-original-endings.json
        # exercises the jump from a completed estimate to a terminal search.
        board = ".WBBBBB..WWWW...WWBWBBBBWBWBWWBBWBBWBBWBWWBBWBWBW.WBBWBB.WWWWW.."
        self.check_exact(board, "B")
        own, other = masks(board, "B")
        _, _, complete = self.run_search(own, other)
        move, depth, nodes = self.run_search(own, other, complete - 1)
        self.assertEqual((depth, nodes), (7, complete - 1))
        self.assertIn(move, {1 << i for i in successors(board, "B")})

        checked = 0
        for seed in range(12):
            rng = Random(seed)
            board, side = OPENING, "B"
            while board.count(".") > 7:
                choices = successors(board, side)
                if not choices:
                    side = opponent(side)
                    choices = successors(board, side)
                    if not choices:
                        break
                board = rng.choice(list(choices.values()))
                side = opponent(side)
            if len(successors(board, side)) >= 2:
                self.check_exact(board, side)
                checked += 1
        self.assertGreaterEqual(checked, 8)


def benchmark(path):
    """Reconstruct the photographed turns from the fixed-depth lookahead report."""
    run = planner(LIBRARY)
    report = json.loads(path.read_text())["trial"]
    board = report["first"]["board"]
    rows = []
    for turn in report["verified_moves"]:
        side = turn["side"]
        choices = successors(board, side)
        if side == "B":
            own, other = masks(board, side)
            start = perf_counter_ns()
            move, depth, nodes = run(own, other)
            elapsed_ms = (perf_counter_ns() - start) / 1e6
            if move not in {1 << cell for cell in choices} or nodes > LIMIT:
                raise ValueError("Illegal choice or exceeded node budget")
            rows.append(dict(empty=board.count("."), cell=move.bit_length() - 1,
                             depth=depth, nodes=nodes, ms=round(elapsed_ms, 3)))
        board = choices[turn["cell"]]
    if board != report["last"]["board"]:
        raise ValueError("Recorded moves did not reproduce the terminal position")
    print(json.dumps(dict(budget=LIMIT, positions=len(rows), rows=rows,
                          median_ms=median(r["ms"] for r in rows),
                          max_ms=max(r["ms"] for r in rows)), indent=2))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("library", type=Path)
    cli.add_argument("--positions", type=Path)
    args = cli.parse_args()
    LIBRARY = args.library
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(DiscSearch)
    if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():
        raise SystemExit(1)
    if args.positions:
        benchmark(args.positions)
