"""Rebuild and test the maze player's low-charge choice using the pictured score factors."""
import argparse
import json
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
SHARED = run_path(str(HERE.parent / "low-charge/study.py"))
SIGNATURE = "def bank_adjacent_stairs(cells, player, stairs, charge, proposed):"
HELPER = """def flower_outvalues_stairs(floor, nutrients, charge):
    # Score is floor times nutrients. One flower adds floor points and an ascent adds nutrients.
    return 2 <= charge <= 7 and 0 < nutrients < floor


"""
CALL = "            key = bank_adjacent_stairs(cells, player, stairs, charge, key)"


def build(parent, output):
    replacements = [(SIGNATURE, HELPER + SIGNATURE),
                    (CALL, "            if not flower_outvalues_stairs(floor, food, charge):\n    " + CALL)]
    identity = SHARED["build"](parent, output, replacements=replacements)
    return identity


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="mode", required=True)
    make = commands.add_parser("build")
    make.add_argument("parent", type=Path)
    make.add_argument("output", type=Path)
    run = commands.add_parser("run")
    run.add_argument("book", type=Path)
    run.add_argument("kit", type=Path)
    commands.add_parser("audit")
    args = parser.parse_args()
    if args.mode == "build":
        report = build(args.parent, args.output)
    elif args.mode == "run":
        report = SHARED["play"](args.book.resolve(), args.kit.resolve(), "priced", folder=HERE)
    else:
        report = SHARED["audit"](folder=HERE, challenger="priced")
    print(json.dumps(report, indent=2))
