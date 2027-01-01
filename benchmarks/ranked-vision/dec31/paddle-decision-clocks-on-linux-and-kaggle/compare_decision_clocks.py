"""Measure how closely Linux predicted each numbered practice player's missed decisions."""

import argparse
from collections import Counter
import json
from pathlib import Path
from statistics import mean


def compare(local, hosted):
    if (local["registration"] != hosted["registration"]
            or set(local["games"]) != set(hosted["games"]) or not local["games"]):
        raise ValueError("Clock audits use different registered schedules")
    rows = []
    totals = {"linux": Counter(), "kaggle": Counter()}
    for game, arms in local["games"].items():
        if set(arms) != set(hosted["games"][game]):
            raise ValueError(f"Clock audits use different players on {game}")
        for arm, first in arms.items():
            second = hosted["games"][game][arm]
            if any(first[k] != second[k] for k in ("player", "seed", "expected_slots")):
                raise ValueError(f"Clock audits use different game conditions on {game}/{arm}")
            row = dict(condition=game, arm=arm, seed=first["seed"], player=first["player"])
            for label, receipt in (("linux", first), ("kaggle", second)):
                totals[label].update(receipt["missing_by_clock"])
                row[label] = dict(raw=receipt["raw_score"], missed=receipt["missed_slots"],
                                  awaiting_receipt=receipt["missing_by_clock"]["before_reply_arrived"])
            rows.append(row)
    errors = [abs(r["linux"]["missed"] - r["kaggle"]["missed"]) for r in rows]
    scored = [r for r in rows if all(r[k]["raw"] is not None for k in ("linux", "kaggle"))]
    return dict(registration=local["registration"], linux_report=local["source_report"],
                kaggle_report=hosted["source_report"], pairs=rows, exact_missed_slots=errors.count(0),
                mean_absolute_slot_error=mean(errors), max_absolute_slot_error=max(errors),
                raw_score_pairs=len(scored), equal_raw_scores=sum(r["linux"]["raw"] == r["kaggle"]["raw"] for r in scored),
                missing_slots={k: dict(v) for k, v in totals.items()})


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("linux", type=Path)
    cli.add_argument("kaggle", type=Path)
    args = cli.parse_args()
    print(json.dumps(compare(json.loads(args.linux.read_bytes()), json.loads(args.kaggle.read_bytes())), indent=2))
