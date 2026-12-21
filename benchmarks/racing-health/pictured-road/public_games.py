"""Compare four regular practice games to the previous selected notebook's circuit."""

import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
WAREHOUSE = HERE.parents[1] / "crate-pushing"
sys.path.insert(0, str(WAREHOUSE / "goal-check"))
from roster import compare_circuits, read, read_circuit, retain_circuit


def compare():
    ids = read(HERE / "identity.json")
    baseline = read_circuit(WAREHOUSE / "walking-cost/public-games", ids["installed"])
    candidate = read_circuit(HERE / "public-games", ids["trial"])
    return compare_circuits(baseline, candidate)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--retain", type=Path)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    if args.retain:
        retain_circuit(args.retain, HERE / "public-games", read(HERE / "identity.json")["trial"])
    results = compare()
    if args.check:
        assert results == read(HERE / "public-games.json")
        assert all(game["qualifies"] for game in results.values())
    print(json.dumps(results, indent=2))
