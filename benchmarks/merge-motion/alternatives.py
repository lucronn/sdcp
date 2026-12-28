"""Inspect the complete delayed intervals of the first frozen player offline."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from itertools import pairwise
import json
from pathlib import Path
from runpy import run_path
import sys


TRIAL = "c5aa44529cba79723ce772465af127e0b4211db24b3d9051ebe9f201a9e234d1"
KEYS = {"l": "ArrowRight", "j": "ArrowDown", "h": "ArrowLeft", "k": "ArrowUp"}


def inspect(path, slide, planner):
    result = json.loads(path.read_bytes())
    if result["original_measure"]["notebook"] != TRIAL:
        raise ValueError("Unexpected notebook")
    summary, cases = Counter(), []
    for first, second in pairwise(result["attempts"]):
        if second["frame"] - first["frame"] != 12:
            continue
        if first["outcome"] != "verified":
            raise ValueError("The earlier slide is unconfirmed")
        moved, _ = slide(first["before"], KEYS[first["key"]])
        children, votes = [], Counter()
        for cell, value in enumerate(moved):
            if value:
                continue
            for spawn, weight in ((2, 9), (4, 1)):
                board = moved[:cell] + [spawn] + moved[cell + 1:]
                children.append(board)
                ranks = tuple(value.bit_length() - 1 if value else 0 for value in board)
                choice = planner(ranks)
                if choice is None:
                    raise ValueError("Missing planner vote")
                votes["ljhk"[choice]] += weight
        safe = {k: n for k, n in votes.items() if all(slide(b, KEYS[k])[0] != b for b in children)}
        top = votes.most_common(1)[0][0]
        winners = [k for k, n in safe.items() if n == max(safe.values())]
        summary["intervals"] += 1
        summary["leading_key_blocked"] += top not in safe
        summary["all_leaders_blocked"] += max(safe.values(), default=0) < max(votes.values())
        summary["safe_supported"] += bool(safe)
        summary["unique_safe_leader"] += len(winners) == 1
        summary["crowded"] += moved.count(0) <= 6
        cases.append(dict(frame=first["frame"], votes=votes, supported=safe, next_observed=second["key"]))
    return dict(seed=result["original_measure"]["seed"], sha256=sha256(path.read_bytes()).hexdigest(),
                summary=summary, cases=cases)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("benchmarks", type=Path)
    cli.add_argument("installed", type=Path)
    cli.add_argument("reports", type=Path, nargs="+")
    args = cli.parse_args()
    sys.path.insert(0, str(args.installed.resolve()))
    from merge_board import merge_direction

    referee = run_path(str(args.benchmarks / "animated-number-merge/check.py"))
    print(json.dumps([inspect(p, referee["slide"], merge_direction) for p in args.reports], indent=2))
