"""Recompute the boundary and sensitivity results from the compressed per-turn ledgers."""
from argparse import ArgumentParser
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re


def rows(path):
    with gzip.open(path, "rt") as stream:
        records = [json.loads(line) for line in stream]
    for index, (frame, request, live, emitted) in enumerate(records, 1):
        if frame != 4 * index or not re.fullmatch("[0-9a-f]{64}", request):
            raise ValueError(f"Invalid request identity or frame in {path.name}")
        for tool, params in (live, emitted):
            if not isinstance(tool, str) or not isinstance(params, dict):
                raise ValueError(f"Invalid action in {path.name}")
    return records


def comparison(reference, actual):
    first = None
    matches = live_matches = 0
    for expected, arrived in zip(reference, actual, strict=True):
        frame, request, original, action = arrived
        if arrived[:3] != expected[:3]:
            raise ValueError(f"Different source observation or live reply at frame {frame}")
        if action == expected[-1]:
            matches += 1
        elif first is None:
            first = {"frame": frame, "request": request, "fresh": expected[-1], "actual": action}
        live_matches += action == original
    return {"turns": len(actual), "matches_fresh": matches, "matches_live": live_matches,
            "first_same_as_fresh": actual[0][-1] == reference[0][-1], "first_difference": first}


def verify(root, schedule):
    report = json.loads((root / "results.json").read_bytes())
    order = json.loads(schedule.read_bytes())
    if len(order) != 32 or sha256(schedule.read_bytes()).hexdigest() != report["schedule_sha256"]:
        raise ValueError("Different rehearsal schedule")
    fresh = {}
    for name in set(order):
        entries = rows(root / f"fresh-{name}.jsonl.gz")
        counts = {"turns": len(entries), "matches_live": sum(r[2] == r[3] for r in entries)}
        if counts != report["fresh"][name]:
            raise ValueError(f"Fresh reference totals differ for {name}")
        fresh[name] = entries

    totals = {}
    for label, sequence in (("forward", order), ("reverse", order[::-1])):
        records = report["orders"][label]["episodes"]
        totals[label] = {"turns": 0, "matches_fresh": 0, "matches_live": 0, "first_actions_matched": 0}
        for index, (name, saved) in enumerate(zip(sequence, records, strict=True), 1):
            computed = comparison(fresh[name], rows(root / f"{label}-{index:02}.jsonl.gz"))
            if saved != {"episode": index, "recording": name, **computed}:
                raise ValueError(f"Different {label} record at episode {index}")
            for key in ("turns", "matches_fresh", "matches_live"):
                totals[label][key] += computed[key]
            totals[label]["first_actions_matched"] += computed["first_same_as_fresh"]

    control = comparison(fresh["exchanged"], rows(root / "known-difference.jsonl.gz"))
    if control != report["known_difference"]:
        raise ValueError("Sensitivity-control counts differ from the raw responses")
    clean = all(t["matches_fresh"] == t["turns"] for t in totals.values())
    expected_status = "matched" if clean and control["first_difference"] else "failed"
    if report["status"] != expected_status:
        raise ValueError("The summary status disagrees with the original ledgers")
    return {"status": expected_status, "orders": totals, "sensitivity": control}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--schedule", type=Path, default=Path(__file__).with_name("schedule.json"))
    args = parser.parse_args()
    print(json.dumps(verify(args.directory, args.schedule), indent=2))
