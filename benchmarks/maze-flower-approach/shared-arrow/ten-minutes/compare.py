"""Compare the paired live clocks, checking the opening and the earlier 45-second run."""

import argparse
import itertools
import json
from pathlib import Path

from audit import DAY, HERE, ledger, read, save
from pair_choices import abandoned_landings, acknowledged, choices


def prefix(a, b):
    for i, (old, new) in enumerate(zip(a, b)):
        if old["frame"] != new["frame"]:
            return {
                "matching_decisions": i,
                "reason": "different delivered frames",
                "frames": [old["frame"], new["frame"]],
            }
        if (old["tool"], old["params"], old["image_sha256"]) != (
            new["tool"],
            new["params"],
            new["image_sha256"],
        ):
            return {
                "matching_decisions": i,
                "frame": new["frame"],
                "reason": "action or picture differed",
                "identical_picture": old["image_sha256"] == new["image_sha256"],
                "old_action": [old["tool"], old["params"]],
                "new_action": [new["tool"], new["params"]],
            }
    return {"matching_decisions": min(len(a), len(b)), "reason": "end of common clock"}


def key_sequence(rows):
    """Preserve issue order and stop where the following receipt cannot confirm a key."""
    result = []
    for row, following in itertools.pairwise(rows):
        if row["tool"] != "press_key":
            continue
        if not acknowledged(row, following):
            return result, row["frame"]
        result.append(
            {
                "frame": row["frame"],
                "seconds": row["seconds"],
                "key": row["params"]["key"],
                "pictured_hud": row.get("hud"),
                "picture": row["image_sha256"],
            }
        )
    return result, rows[-1]["frame"] if rows[-1]["tool"] == "press_key" else None


def first_direction_change(parent, trial):
    a, stop_a = key_sequence(parent)
    b, stop_b = key_sequence(trial)
    n = next(
        (i for i, (x, y) in enumerate(zip(a, b)) if x["key"] != y["key"]),
        min(len(a), len(b)),
    )
    return {
        "common_acknowledged_keys": n,
        "last_matching_key": {"parent": a[n - 1], "trial": b[n - 1]} if n else None,
        "first_different_key": {"parent": a[n], "trial": b[n]}
        if n < min(len(a), len(b))
        else None,
        "unconfirmed_at_end_of_reconstructed_sequence": {
            "parent": stop_a,
            "trial": stop_b,
        },
    }


def compare(runs, audits):
    reports = {role: read(audits / role / "audit.json") for role in ("parent", "trial")}
    rows = {role: ledger(runs / role) for role in reports}
    parent, trial = reports.values()
    assert parent["seed"] == trial["seed"]
    assert parent["pictured_date"] == trial["pictured_date"] == DAY
    assert parent["opening"] == trial["opening"]
    assert all(r["matched_actions"] == len(rows[role]) for role, r in reports.items())
    full = all(r["clock_complete"] and r["clean_inputs"] for r in reports.values())
    peaks = {role: r["pictured_peak"]["score"] for role, r in reports.items()}
    common = min(peaks.values())
    diff = peaks["trial"] - peaks["parent"]
    reached = {
        role: next(
            r["seconds"] for r in turns if r.get("hud") and r["hud"]["score"] >= common
        )
        for role, turns in rows.items()
    }
    starts = {
        role: [
            a["first_observed_frame"]
            for a in read(runs / role / "practice.json")["maze_attempts"]
        ]
        for role in reports
    }
    pairs = read(audits / "trial" / "pairs.json")
    matched = choices(rows, pairs, starts)
    old = {}
    for role in reports:
        short = ledger(HERE.parent / "records" / ("october-" + role))
        now = [r for r in rows[role] if r["frame"] < 900]
        old[role] = prefix(short, now)
    raw = sum(r["storage"]["jpeg_bytes"] for r in reports.values())
    compressed = sum(r["storage"]["stream_bytes"] for r in reports.values())
    return {
        "eligible_full_comparison": full,
        "result": ("win" if diff > 0 else "loss" if diff < 0 else "tie")
        if full
        else "incomplete",
        "pictured_peaks": peaks,
        "trial_minus_parent": diff,
        "common_score": common,
        "first_at_or_above_common_s": reached,
        "cut_scores": {
            cut: {role: r["clock_cuts"][cut]["score"] for role, r in reports.items()}
            for cut in ("45", "120", "300", "600")
        },
        "first_pair_difference": prefix(rows["parent"], rows["trial"]),
        "matched_key_order": first_direction_change(rows["parent"], rows["trial"]),
        "same_picture_followups": matched,
        "original_45_second_prefix": old,
        "delivered_decisions": {role: r["delivered"] for role, r in reports.items()},
        "issued_arrow_keys": {
            role: sum((row.get("key") or "").startswith("Arrow") for row in turns)
            for role, turns in rows.items()
        },
        "missing_decisions": {
            role: len(r["missing_frames"]) for role, r in reports.items()
        },
        "attempts": {
            role: [a["peak"]["score"] if a["peak"] else None for a in r["attempts"]]
            for role, r in reports.items()
        },
        "trial_early_arrows": trial["early_arrows"],
        "abandoned_landings": abandoned_landings(rows["trial"], pairs),
        "camera": {
            "jpeg_bytes": raw,
            "stream_bytes": compressed,
            "fraction_saved": 1 - compressed / raw,
        },
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", type=Path)
    parser.add_argument("audits", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = compare(args.runs, args.audits)
    save(args.output, result)
    print(json.dumps(result, indent=2))
