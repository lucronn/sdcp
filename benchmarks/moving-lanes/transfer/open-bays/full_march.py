"""Reconcile a frozen steering trial against the earlier full-length March game."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

from games import BOOKS, first_difference
from finish import final_landing

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "river-edges/full-clock"))
from compare import compare


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("earlier", type=Path)
    cli.add_argument("revised", type=Path)
    args = cli.parse_args()
    result = compare(args.earlier, args.revised, reference_seconds=600, notebook=BOOKS["revised"][1])
    result["control_comparison"] = first_difference(args.earlier, args.revised)
    result["winning_landing"] = final_landing(args.revised, result["observed_bay_changes"])
    print(json.dumps(result, indent=2))
