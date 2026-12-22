"""Read the last observed position and enumerate the remaining five squares."""
from argparse import ArgumentParser
from itertools import combinations
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "unchanged-squares"))
from replay import stream


def check(source, camera):
    sys.path.insert(0, str(source.resolve()))
    import agent
    import minefield

    player = minefield.Minefield()
    for obs, expected in stream(camera):
        assert list(player.decide(obs, agent.slide_number)) == expected
    board = player.board
    width = player.grid.width
    safe, mines = minefield.forced_squares(board, width, player.confirmed_flags)
    hidden = {i for i, value in enumerate(board) if value == minefield.COVERED}
    unknown = sorted(hidden - mines)
    assert len(unknown) == 5 and player.flag_total is not None
    remaining = player.flag_total - len(mines)
    equations = [(minefield.adjacent(i, width, len(board) // width), value)
                 for i, value in enumerate(board) if value >= 0]
    layouts = []
    for placement in combinations(unknown, remaining):
        filled = mines.union(placement)
        if all(len(neighbors & filled) == value for neighbors, value in equations):
            layouts.append(placement)
    assert layouts
    return {
        "frame": obs.frame, "safe_open": len(board) - len(hidden),
        "visible_flags": sorted(player.confirmed_flags), "opening_total": player.flag_total,
        "current_printed_remainder": player.balance,
        "unread_clues": [i for i, value in enumerate(board) if value == minefield.UNREAD],
        "known_mines": sorted(mines), "undecided": unknown, "local_safe": sorted(safe),
        "help": player.help, "layouts": len(layouts),
        "safe_under_all": sorted(set(unknown) - set().union(*layouts)),
        "mines_in_each_layout": layouts,
    }


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("camera", type=Path)
    args = cli.parse_args()
    print(json.dumps(check(args.source, args.camera), indent=2, default=int))
