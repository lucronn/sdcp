"""Audit both complete cameras, compare reserve lookups, and retain actual later outcomes."""
from argparse import ArgumentParser
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
SHORT = HERE.parent / "short-crossing"
sys.path.insert(0, str(SHORT))
from crossings import visits

shared = run_path(str(SHORT / "score.py"))
QUAL = shared["QUAL"]
read, save = shared["read"], shared["save"]


def score(root, case, study):
    config = read(study)
    seconds = config["seconds"]
    pins = {role: study.parent / name for role, name in config["pins"].items()}
    result = shared["compare_day"](case, root / "records", days=config["days"], pins=pins, seconds=seconds)
    result["first_outcomes"] = {}
    for role in ("parent", "trial"):
        game, package = root / "games" / role, root / "packages" / role
        # Each replay imports its own frozen notebook source and native helpers.
        trace = json.loads(subprocess.check_output([sys.executable, HERE / "recall.py", game, package, str(seconds)]))
        rows = shared["ledger"](game)
        audit = read(root / "records" / role / "audit.json")
        player = result["players"][role]
        player["floor_four"] = visits(rows, audit["attempts"])
        player["furthest_floor"] = max(row["hud"]["floor"] for row in rows if row.get("hud"))
        player["clean_receipts"] = sum(shared["clean_receipt"](b, a) for a, b in zip(rows, rows[1:]))
        player["recall"] = trace
        native, = read(game / "gga_run_details.json")["per_game_results"]
        if (trace["matched"] != len(rows) or player["clean_receipts"] != len(rows)-1
                or native["picture_stats"]["drawn"] != seconds * 20):
            result["eligible"] = False
        if result["first_different_action"]:
            result["first_outcomes"][role] = shared["after_fork"](rows, result["first_different_action"])
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("case")
    args = cli.parse_args()
    result = score(args.root.resolve(), args.case, HERE / "study.json")
    save(args.root / "evidence/score.json", result)
    print(result["eligible"], result["trial_minus_selected"])
