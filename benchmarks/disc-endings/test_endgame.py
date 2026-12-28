"""Check a published independent decision table and its eight board symmetries."""
from argparse import ArgumentParser
import json
from pathlib import Path
from runpy import run_path


def orientations(board, scores):
    cells = list(range(64))
    for rotation in range(4):
        for mirror in (False, True):
            indices = [cells[i ^ 7] if mirror else cells[i] for i in range(64)]
            view = "".join(board[i] for i in indices)
            margins = {indices.index(cell): score for cell, score in scores.items()}
            yield rotation, mirror, view, margins
        cells = [cells[(7 - col) * 8 + row] for row in range(8) for col in range(8)]


def check(parent, trial, decision, search_tests):
    helpers = run_path(str(search_tests))
    masks = helpers["masks"]
    previous = helpers["planner"](parent)
    revised = helpers["planner"](trial)
    record = json.loads(decision.read_text())
    board = record["board"]
    scores = {int(cell): score for cell, score in record["scores"].items()}
    assert board.count(".") == 16 and max(scores.values()) == 2
    assert sum(score >= 0 for score in scores.values()) == 1
    assert previous(*masks(board, "B")) == (1 << record["cell"], record["depth"], record["nodes"])
    assert scores[record["cell"]] == -8

    rows = []
    for rotation, mirror, view, margins in orientations(board, scores):
        own, other = masks(view, "B")
        assert set(helpers["successors"](view, "B")) == set(margins)
        move, depth, nodes = revised(own, other)
        cell = move.bit_length() - 1
        assert move == 1 << cell and margins[cell] == 2
        assert depth == 16 and 0 < nodes <= 450_000
        # With one node less, the last completed estimate must survive.
        fallback = revised(own, other, nodes - 1)
        assert fallback[1:] == (11, nodes - 1)
        assert fallback[0] in {1 << i for i in margins}
        # Find a parent search with the same completed depth, before it
        # finishes any intermediate iterations that the new solver skips.
        low, high = 1, nodes - 1
        while low <= high:
            budget = (low + high) // 2
            old_move, old_depth, _ = previous(own, other, budget)
            if old_depth == fallback[1]:
                assert old_move == fallback[0]
                break
            if old_depth < fallback[1]:
                low = budget + 1
            else:
                high = budget - 1
        else:
            raise AssertionError("Missing parent fallback depth")
        assert revised(own, other, nodes) == (move, depth, nodes)
        rows.append(dict(rotation=rotation * 90, mirror=mirror, cell=cell,
                         margin=margins[cell], depth=depth, nodes=nodes,
                         interrupted_cell=fallback[0].bit_length() - 1,
                         interrupted_depth=fallback[1]))
    opening = helpers["OPENING"]
    for position in [opening, *helpers["successors"](opening, "B").values()]:
        pair = masks(position, "B" if position == opening else "W")
        assert previous(*pair) == revised(*pair) == revised(*pair, 900_000)
    return dict(frame=record["frame"], parent_cell=record["cell"],
                parent_margin=scores[record["cell"]], early_matches=5, orientations=rows)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("parent", "trial", "decision", "search_tests"):
        cli.add_argument(arg, type=Path)
    print(json.dumps(check(**vars(cli.parse_args())), indent=2))
