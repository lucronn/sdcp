"""Check the observed flag placements, ending and complete organizer game."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "counted-endgame"))
from check_endgame import compare


def report(captures, case):
    pair = compare(captures, case, HERE)
    trial = pair["players"]["trial"]
    if case == "f":
        pair["passed"] = (pair["passed"] and trial["won"] and trial["board_marks"] > 0
                          and trial["first_board_mark_after_80"] is not None)
    return pair


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("captures", type=Path)
    cli.add_argument("case", choices=("f", "j"))
    opts = cli.parse_args()
    print(json.dumps(report(opts.captures, opts.case), indent=2))
