"""Run calibration F or a fresh registered Linux comparison."""
import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "pennant"))
from pair import run

DATES = dict(f="2027-02-11", j="2027-02-19", k="2027-02-21", l="2027-02-23", m="2027-02-25")
FRESH = ("j", "k", "l", "m")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("board", choices=DATES)
    cli.add_argument("root", type=Path)
    args = cli.parse_args()
    order = ("release", "trial") if args.board in ("j", "l") else ("trial", "release")
    if args.board == "f":
        order = ("trial",)
    run(args.board, args.root.resolve(), study=HERE, schedule=DATES, order=order)
