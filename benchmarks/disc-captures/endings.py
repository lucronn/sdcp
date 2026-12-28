"""Solve each late photographed turn. Margins are black discs minus white."""
from functools import lru_cache
import json
from pathlib import Path
import sys


def rays(cell):
    row, col = divmod(cell, 8)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            ray = []
            y, x = row + dy, col + dx
            while (dx or dy) and 0 <= y < 8 and 0 <= x < 8:
                ray.append(8 * y + x)
                y += dy
                x += dx
            if len(ray) >= 2:
                yield ray


LINES = [list(rays(cell)) for cell in range(64)]
OTHER = {"B": "W", "W": "B"}


def options(board, side, empty):
    for cell in empty:
        flips = []
        for ray in LINES[cell]:
            for index, square in enumerate(ray):
                if board[square] != OTHER[side]:
                    if board[square] == side:
                        flips.extend(ray[:index])
                    break
        if flips:
            placed = list(board)
            for square in flips + [cell]:
                placed[square] = side
            yield cell, "".join(placed), tuple(i for i in empty if i != cell)


@lru_cache(maxsize=75000)
def solve(board, side, empty, alpha, beta, passed=False):
    best = -65
    for cell, child, remaining in options(board, side, empty):
        score = -solve(child, OTHER[side], remaining, -beta, -alpha)
        best = max(best, score)
        alpha = max(alpha, best)
        if alpha >= beta:
            break
    if best != -65:
        return best
    if passed or not empty:
        return board.count(side) - board.count(OTHER[side])
    return -solve(board, OTHER[side], empty, -beta, -alpha, True)


def audit(report):
    rows = []
    prior = report["first"]
    for turn in report["history"]:
        board = prior["board"]
        empty = tuple(sorted((i for i, c in enumerate(board) if c == "."),
                             key=lambda i: i not in (0, 7, 56, 63)))
        if len(empty) <= 12:
            side, cell = turn["side"], turn["cell"]
            values = {}
            for move, child, remaining in options(board, side, empty):
                if move == cell and child != turn["board"]:
                    raise ValueError("Pictured transition differs")
                score = -solve(child, OTHER[side], remaining, -65, 65)
                values[move] = score if side == "B" else -score
            best = (max if side == "B" else min)(values.values())
            rows.append(dict(empty=len(empty), side=side, cell=cell, board=board,
                             frame=turn["pictured_frame"], options=values,
                             best=best, chosen=values[cell]))
        prior = turn
    if prior["board"] != report["last"]["board"] or rows[-1]["chosen"] != report["margin"]:
        raise ValueError("Terminal margin differs")
    return dict(notebook=report["notebook"], seed=report["seed"],
                margin="Black minus White with optimal continuation", rows=rows)


if __name__ == "__main__":
    result = audit(json.loads(Path(sys.argv[1]).read_text()))
    with Path(sys.argv[2]).open("x") as output:
        json.dump(result, output, indent=2)
        output.write("\n")
    for row in result["rows"]:
        print(row["empty"], row["side"], row["cell"], row["chosen"], row["best"], row["options"])
