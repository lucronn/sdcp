"""Compare a full July game with its own 90-second first attempt."""
from argparse import ArgumentParser
import json
from pathlib import Path

from score_pair import BOOKS, COURSES
from log_overlap import measure
from finish import final_landing
from compare import compare


def review(originals, role, source):
    pin = BOOKS[role][1]
    short = originals / ("onward-" + role + "-july")
    full = originals / ("full-onward-" + role + "-july")
    result = compare(short, full, notebook=pin, reference_notebook=pin, course=COURSES["july"])
    occupied = result["observed_bay_changes"]
    result["winning_landing"] = final_landing(full, occupied)
    result["log_alignment"] = measure(source, full, occupied[0]["seconds"] if occupied else 0.,
                                      opportunity_after=43.6)
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("originals", type=Path)
    cli.add_argument("role", choices=BOOKS)
    cli.add_argument("source", type=Path)
    cli.add_argument("--check", type=Path)
    args = cli.parse_args()
    result = review(args.originals, args.role, args.source)
    if args.check:
        assert result == json.loads(args.check.read_bytes())
        print("The original full game and short prefix reproduce the July scorecard.")
    else:
        print(json.dumps(result, indent=2))
