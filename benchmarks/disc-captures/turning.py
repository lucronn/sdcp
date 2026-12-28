"""Audit each recorded board backwards. A1 is the top left, B moves first."""
import ctypes as c
import json
from pathlib import Path
import sys

from endings import audit, options, solve, OTHER

LIB = c.CDLL(str(Path(__file__).with_name("exact.so").resolve()))
U64 = c.c_ulonglong
LIB.exact.argtypes = U64, U64, U64, c.POINTER(U64), c.POINTER(c.c_int)
CAP = 60_000_000


def name(i):
    return chr(65 + i % 8) + str(i // 8 + 1)


def exact(board, side):
    masks = [sum(1 << i for i, value in enumerate(board) if value == color)
             for color in (side, OTHER[side])]
    nodes, move = U64(), c.c_int()
    score = LIB.exact(*masks, CAP, c.byref(nodes), c.byref(move))
    return (None if score == 100 else score if side == "B" else -score), move.value, nodes.value


def diagnose(path):
    report = json.loads(path.read_text())
    oracle = audit(report)["rows"]
    solve.cache_clear()
    comparisons = 0
    for row in oracle:
        board, side = row["board"], row["side"]
        empty = tuple(i for i, value in enumerate(board) if value == ".")
        for cell, child, _ in options(board, side, empty):
            assert exact(child, OTHER[side])[0] == row["options"][cell]
            comparisons += 1
    history = report["history"]
    rows = []
    chosen = report["margin"]
    for prev, turn in reversed(list(zip(history, history[1:]))):
        board, side = prev["board"], turn["side"]
        empty = tuple(i for i, value in enumerate(board) if value == ".")
        if len(empty) > 18:
            break
        children = {i: child for i, child, _ in options(board, side, empty)}
        assert children[turn["cell"]] == turn["board"]
        score, best, nodes = exact(board, side)
        if len(empty) <= 12:
            expected = next(row for row in oracle if row["board"] == board)
            assert score == expected["best"] and chosen == expected["chosen"]
            best = next(i for i, val in expected["options"].items() if val == score)
        if score is not None:
            assert best in children
            if best != turn["cell"]:
                assert exact(children[best], OTHER[side])[0] == score
        row = dict(empty=len(empty), board=board, pictured=prev["pictured_frame"],
                   side=side, move=name(turn["cell"]), cell=turn["cell"],
                   request=turn.get("request"), delivered=turn.get("delivered"),
                   chosen=chosen, best=score, alternative=name(best) if score != chosen
                   and score is not None else None, nodes=nodes)
        rows.append(row)
        print(path.parent.name, len(empty), side, row["move"], chosen, score, row["alternative"], nodes, flush=True)
        if score is None or (side == "B" and chosen < 0 <= score):
            break
        chosen = score
    return dict(seed=report["seed"], notebook=report["notebook"], margin=report["margin"],
                independent_children=comparisons, rows=rows)


if __name__ == "__main__":
    result = dict(cap_per_search=CAP, margins="Black minus White, optimal continuation",
                  cells="A1 top left, H8 bottom right", runs={})
    for arg in sys.argv[1:-1]:
        path = Path(arg)
        result["runs"][path.parent.name] = diagnose(path)
    with Path(sys.argv[-1]).open("x") as out:
        json.dump(result, out, indent=2)
        out.write("\n")
