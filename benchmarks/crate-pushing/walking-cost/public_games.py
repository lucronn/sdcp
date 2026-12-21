"""Compare the trial's four public games with the selected notebook's published circuit."""

import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "goal-check"))
from roster import compare_circuits, read, read_circuit, retain_circuit


def report():
    ids = read(HERE / "identity.json")
    baseline = read_circuit(
        HERE.parent / "goal-check/public-games/trial", ids["installed"]
    )
    trial = read_circuit(HERE / "public-games", ids["trial"])
    return compare_circuits(baseline, trial)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--retain", type=Path)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    if args.retain:
        retain_circuit(
            args.retain, HERE / "public-games", read(HERE / "identity.json")["trial"]
        )
    results = report()
    if args.check:
        assert results == read(HERE / "public-games.json")
    print(json.dumps(results, indent=2))
