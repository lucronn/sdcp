"""Check score, picture and control parity on the four regular contest games."""

import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "crate-pushing/goal-check"))
from roster import compare_circuits, read, read_circuit, retain_circuit


def report():
    ids = read(HERE / "identity.json")
    original = read_circuit(
        HERE.parents[1] / "block-court/public-games", ids["selected"]
    )
    actual = read_circuit(HERE / "regular-games", ids["candidate"])
    return compare_circuits(original, actual)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--retain", type=Path)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    if args.retain:
        retain_circuit(
            args.retain,
            HERE / "regular-games",
            read(HERE / "identity.json")["candidate"],
        )
    result = report()
    if args.check:
        assert read(HERE / "regular-games.json") == result
    print(json.dumps(result, indent=2))
