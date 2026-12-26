"""Check the Kaggle download against either the predecessor or the selected notebook."""
from argparse import ArgumentParser
import json
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent

if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("previous", type=Path)
    cli.add_argument("current", type=Path)
    cli.add_argument("--selected-control",action="store_true")
    args = cli.parse_args()
    previous = HERE.parents[3] / "numbered-tiles/unchanged-picture" if args.selected_control else HERE.parent
    check = run_path(str(HERE.parents[1] / "starters.py"))["check"]
    print(json.dumps(check(args.previous,args.current,studies=(previous,HERE)),indent=2))
