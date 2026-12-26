"""Find and verify the shortest finish before and after the first observed slide on the tied 4×4 board."""

import argparse
import json
import shutil
import subprocess
from collections import deque
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
GOAL = tuple(range(1, 16)) + (0,)


def adjacent(blank):
    return [
        c for c in range(16) if abs(c // 4 - blank // 4) + abs(c % 4 - blank % 4) == 1
    ]


def moved(board, cell):
    blank = board.index(0)
    if cell not in adjacent(blank):
        raise ValueError("Nonadjacent move")
    board = list(board)
    board[blank], board[cell] = board[cell], board[blank]
    return tuple(board)


def shallow_cases():
    distance = {GOAL: 0}
    pending = deque([GOAL])
    while pending:
        board = pending.popleft()
        if distance[board] == 7:
            continue
        for cell in adjacent(board.index(0)):
            after = moved(board, cell)
            if after not in distance:
                distance[after] = distance[board] + 1
                pending.append(after)
    return distance


def audit(swaps_file):
    turns = json.loads(swaps_file.read_bytes())
    original = json.loads((HERE / "unseen.json").read_bytes())
    if len(turns) != original["players"]["trial"]["moves"]:
        raise ValueError("Move ledger length differs from the published game")
    start = tuple(turns[0]["before"])
    state = start
    for turn in turns:
        after = tuple(turn["after"])
        if tuple(turn["before"]) != state or moved(state, after.index(0)) != after:
            raise ValueError("Move ledger contains a nonadjacent or missing slide")
        state = after
    if state != GOAL:
        raise ValueError("Observed finish differs from the solved board")
    controls = shallow_cases()
    first = tuple(turns[0]["after"])
    opening_moves = {cell: moved(start, cell) for cell in adjacent(start.index(0))}
    # From any neighbor the reverse slide restores the observed winning opening.
    targets = {
        start: len(turns),
        **{board: len(turns) + 1 for board in opening_moves.values()},
    }
    targets[first] = len(turns) - 1
    queries = [*controls.items(), *targets.items()]
    with TemporaryDirectory() as temp:
        binary = Path(temp) / "shortest"
        compiler = shutil.which("c++")
        if not compiler:
            raise RuntimeError("A C++17 compiler is required")
        subprocess.run(
            [compiler, "-std=c++17", "-O3", HERE / "shortest.cpp", "-o", binary],
            check=True,
        )
        data = "".join(
            " ".join(map(str, (limit, *board))) + "\n" for board, limit in queries
        )
        lines = subprocess.check_output([binary], input=data, text=True).splitlines()
    result = {}
    for (board, limit), line in zip(queries, lines, strict=True):
        size, *route = map(int, line.split())
        if size != len(route) or size > limit:
            raise ValueError("Invalid route length")
        state = board
        for cell in route:
            state = moved(state, cell)
        if state != GOAL or (board in controls and size != controls[board]):
            raise ValueError("Route or independent breadth-first control differs")
        result[board] = {
            "board": board,
            "minimum_moves": size,
            "blank_positions": route,
        }
    blank = start.index(0)
    arrows = {"ArrowUp": -4, "ArrowDown": 4, "ArrowLeft": -1, "ArrowRight": 1}
    convention = {}
    for key, step in arrows.items():
        if blank + step not in opening_moves or blank - step not in opening_moves:
            continue
        gap = 1 + result[opening_moves[blank + step]]["minimum_moves"]
        tile = 1 + result[opening_moves[blank - step]]["minimum_moves"]
        convention[key] = {
            "gap_total": gap,
            "tile_total": tile,
            "worst_total": max(gap, tile),
        }
    if moved(start, blank - arrows[turns[0]["key"]]) != first:
        raise ValueError(
            "The pictured first slide disagrees with the registered tile convention"
        )
    return {
        "shuffle": original["shuffle"],
        "first_slide_frame": turns[0]["frame"],
        "first_key": turns[0]["key"],
        "breadth_first_controls": len(controls),
        "recorded_moves": len(turns),
        "opening": result[start],
        "after_first_slide": result[first],
        "opening_arrows": convention,
        "neighbor_solutions": [result[board] for board in opening_moves.values()],
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("swaps", type=Path)
    cli.add_argument("output", type=Path)
    a = cli.parse_args()
    result = audit(a.swaps)
    a.output.write_text(json.dumps(result, indent=2) + "\n")
    print(
        result["breadth_first_controls"],
        result["opening"]["minimum_moves"],
        result["after_first_slide"]["minimum_moves"],
    )
