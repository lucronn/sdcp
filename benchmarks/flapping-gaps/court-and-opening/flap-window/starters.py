"""Recheck the two successive Kaggle downloads on the organizer's four starters."""
from argparse import ArgumentParser
import json
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent

if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("previous", type=Path)
    cli.add_argument("current", type=Path)
    cli.add_argument("--selected-control", action="store_true",
                     help="Compare to numbered-picture-reuse, the prior selected release")
    args = cli.parse_args()
    baseline = HERE.parents[2] / "numbered-tiles/unchanged-picture" if args.selected_control else HERE.parent
    check = run_path(str(HERE.parent / "starters.py"))["check"]
    print(json.dumps(check(args.previous, args.current, studies=(baseline, HERE)), indent=2))
