"""Reconstruct both games from the original JPEGs, receipts and documented rules."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from assess import GRIDS, assess_run, read


def compare(root, course="fixed_depth"):
    entrants = {
        "release": read(HERE.parent / "builds.json")["release"],
        "trial": read(HERE.parent / "visible-brackets/dispatch/package.json"),
    }
    grid = GRIDS["development" if course == "fixed_depth" else "full_window"]
    results = {name: assess_run(root / name, ids, grid)
               for name, ids in entrants.items()}
    starts = [(row["seed"], row["first"]["image"]) for row in results.values()]
    if len(set(starts)) != 1:
        raise ValueError("Entrants received different seeds or opening images")
    return results


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--course", choices=("fixed_depth", "full_window"), default="fixed_depth")
    args = cli.parse_args()
    args.output.write_text(json.dumps(compare(args.root, args.course), indent=2) + "\n")
