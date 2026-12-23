"""Score actual late-game choices by final disc margin with optimal replies."""
from argparse import ArgumentParser
from functools import lru_cache
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from assess import moves, read


@lru_cache(maxsize=65536)
def options(board, side):
    return moves(board, side)


def margin(board, side):
    other = "W" if side == "B" else "B"
    return board.count(side) - board.count(other)


def exact(board, side, alpha=-65, beta=65):
    other = "W" if side == "B" else "B"
    choices = options(board, side)
    if not choices:
        if not options(board, other):
            return margin(board, side)
        return -exact(board, other, -beta, -alpha)
    best = -65
    for pos in sorted(choices, key=lambda i: i not in (0, 7, 56, 63)):
        value = -exact(choices[pos], other, -beta, -max(best, alpha))
        best = max(best, value)
        if best >= beta:
            break
    return best


def enumerate_black_score(board, side):
    other = "W" if side == "B" else "B"
    children = moves(board, side)
    if not children:
        if not moves(board, other):
            return board.count("B") - board.count("W")
        return enumerate_black_score(board, other)
    values = (enumerate_black_score(child, other) for child in children.values())
    return (max if side == "B" else min)(values)


def review_result(result):
    if not result["terminal"] or result["unreconciled_frames"]:
        raise ValueError("An audited, completed round is required")
    board = result["first"]["board"]
    endings = []
    for event in result["verified_moves"]:
        side, cell = event["side"], event["cell"]
        choices = options(board, side)
        empty = board.count(".")
        if side == "B" and empty <= 10:
            scores = {i: -exact(child, "W") for i, child in choices.items()}
            if empty <= 6:
                assert scores == {i: enumerate_black_score(child, "W") for i, child in choices.items()}
            best = max(scores.values())
            endings.append(dict(empty=empty, position=board, cell=cell,
                                chosen=scores[cell], best=best, options=scores,
                                exhaustive_crosscheck=empty <= 6))
        board = choices[cell]
    if board != result["last"]["board"]:
        raise ValueError("Move history and terminal camera disagree")
    return endings


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("report", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    record = review_result(read(args.report)["trial"])
    args.output.write_text(json.dumps(record, indent=2) + "\n")
