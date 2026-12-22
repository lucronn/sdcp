"""Reproduce the three paired 90-second games from the two public evidence archives."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

from occupied import changes
from support import BASE, TRIAL

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "multiple-frogs"))
from score import score
from check_games import opening_traffic

CASES = {
    "may": ("new-may-90", "edge-1-may", "2027-05-17", "may-bridge-relay"),
    "march": ("new-march-90", "edge-1-march", "2027-03-11", "independent-bridge-mar11"),
    "june": ("baseline-june-90", "edge-1-june", "2027-06-19", "river-edge-jun19"),
}


def compare(previous, latest):
    for name, digest in (("river-edge-1.ipynb", TRIAL), ("multiple-1.ipynb", BASE)):
        assert sha256((latest / "notebooks" / name).read_bytes()).hexdigest() == digest
    results = {}
    for course, (old, new, day, salt) in CASES.items():
        base = latest / old if course == "june" else previous / old
        trial = latest / new
        pair = {}
        for directory, notebook in ((base, BASE), (trial, TRIAL)):
            details = json.loads((directory / "practice.json").read_bytes())
            assert details["practice_date"] == day and details["practice_seed_salt"] == salt
            pair[directory.name] = {"route": score(directory, notebook), "bridge": changes(directory)}
        assert pair[old]["route"]["opening"] == pair[new]["route"]["opening"]
        assert pair[old]["route"]["seed"] == pair[new]["route"]["seed"]
        compared = opening_traffic(base, trial)
        assert all(not any(row) for row in compared["differing_by_more_than_40_rgb_levels"])
        results[course] = pair
    results["fresh_traffic"] = {
        course: opening_traffic(previous / CASES[course][0], latest / "baseline-june-90")
        for course in ("march", "may")
    }
    return results


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("earlier", type=Path)
    cli.add_argument("latest", type=Path)
    cli.add_argument("--check", type=Path)
    args = cli.parse_args()
    results = compare(args.earlier, args.latest)
    if args.check:
        assert results == json.loads(args.check.read_bytes())
        print("The six original games reproduce their continuous routes and pictured bays.")
    else:
        print(json.dumps(results, indent=2))
