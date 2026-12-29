"""Check generated-game accounting on development recordings before registration."""
from argparse import ArgumentParser
from copy import deepcopy
import json
from pathlib import Path
from runpy import run_path
import sys
import unittest


class Referee(unittest.TestCase):
    def first(self, number=0):
        row = deepcopy(after["games"][number])
        assert len(row["history"]) > 2
        return row

    def test_pair(self):
        result = referee["compare"](before, after, args.seed, moves)
        self.assertEqual(result["count"], 16)
        for report in (result["previous"], result["current"]):
            self.assertEqual(sum(report["outcomes"].values()), report["finished"])
            self.assertEqual(report["finished"] + report["illegal"] + report["stalled"], 16)
            self.assertEqual(sum(item["side"] == "W" for item in report["games"]), 8)

    def test_cannot_claim_a_partial_game(self):
        game = self.first()
        game["history"].pop()
        with self.assertRaises(AssertionError):
            grade(game, args.seed, 0, moves)

    def test_reject_corrupt_picture_receipt_and_board(self):
        for key, bad in (("image", ""), ("receipt", {}), ("position", "." * 64),
                         ("frame", 12), ("turn", "B"), ("marker", None)):
            game = self.first()
            self.assertNotEqual(game["history"][1][key], bad)
            game["history"][1][key] = bad
            with self.assertRaises(AssertionError):
                grade(game, args.seed, 0, moves)

    def test_opponent_has_to_use_its_seeded_choice(self):
        game = self.first(1)
        first = game["history"][0]
        first["move"] = next(i for i in moves(first["position"], "B") if i != first["move"])
        with self.assertRaises(AssertionError):
            grade(game, args.seed, 1, moves)

    def test_skipping_the_opening_is_a_stall(self):
        game = self.first()
        game["history"] = game["history"][:1]
        game["history"][0].update(reply=["skip", {}], move=None)
        result = grade(game, args.seed, 0, moves)
        self.assertEqual(result["end"], "stalled")
        self.assertIsNone(result["result"])

    def test_out_of_bounds_and_wrong_turn_are_illegal(self):
        for i in (0, 1):
            game = self.first(i)
            game["history"] = game["history"][:1]
            width, x, y = game["layout"][:3]
            point = dict(x=-1, y=-1) if i == 0 else dict(x=x+3*width+width//2, y=y+2*width+width//2)
            game["history"][0].update(reply=["click", point], move=None)
            result = grade(game, args.seed, i, moves)
            self.assertEqual(result["end"], "illegal")
            self.assertIsNone(result["result"])

    def test_only_terminal_boards_count(self):
        finished = 0
        for game, score in zip(after["games"], after["report"]["games"], strict=True):
            board = game["history"][-1]["position"]
            if any(moves(board, side) for side in "BW"):
                self.assertIsNone(score["result"])
                continue
            finished += 1
            own = board.count(game["side"])
            other = board.count("BW".replace(game["side"], ""))
            self.assertEqual(score["result"] == "win", own > other)
            self.assertEqual(score["result"] == "draw", own == other)
            self.assertEqual(score["result"] == "loss", own < other)
        self.assertGreater(finished, 0)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("benchmarks", "previous", "current"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--seed", type=int, required=True)
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    referee = run_path(str(Path(__file__).resolve().with_name("games.py")))
    grade = referee["grade"]
    moves = run_path(str(args.benchmarks / "disc-placement/assess.py"))["moves"]
    before, after = [json.loads(path.read_bytes()) for path in (args.previous, args.current)]
    unittest.main(argv=["test_games"], verbosity=2)
