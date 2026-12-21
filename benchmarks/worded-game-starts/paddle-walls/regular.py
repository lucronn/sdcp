"""Compare the four regular games to the selected Tetris notebook's archived circuit."""

import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
BENCHMARKS = HERE.parents[1]
sys.path.insert(0, str(BENCHMARKS / "crate-pushing/goal-check"))
from roster import compare_circuits, read, read_circuit, retain_circuit


def report():
    ids = read(HERE / "enclosed-paddle/identity.json")
    baseline = read_circuit(HERE.parent / "block-court/public-games", ids["parent"])
    trial = read_circuit(HERE / "regular-games", ids["candidate"])
    return compare_circuits(baseline, trial)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--retain", type=Path)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    if args.retain:
        retain_circuit(
            args.retain,
            HERE / "regular-games",
            read(HERE / "enclosed-paddle/identity.json")["candidate"],
        )
    result = report()
    if args.check and result != read(HERE / "regular-games.json"):
        raise SystemExit("Regular game receipts differ from the published comparison")
    print(json.dumps(result, indent=2))
