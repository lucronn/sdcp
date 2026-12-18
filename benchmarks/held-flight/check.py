"""Reconcile held movement, both next-position estimates and the photographed game outcomes."""

import gzip
import hashlib
import json
import math
import statistics
import sys
from itertools import pairwise
from pathlib import Path

archive = Path(__file__).resolve().parent.parent / "ship-motion"
if archive.is_dir():
    sys.path.insert(0, str(archive))
from measure import locate_ship, movement_masks, verify_pixels
from practice_hud import confirmed_flight_earnings, pictured_panel, read_panel

SEEDS = (192011, 192037, 192053)
SIDES = ("base", "variant")


def estimates(previous, current):
    if (
        previous.get("ship") is None
        or current.get("ship") is None
        or current["frame"] - previous["frame"] != 4
        or abs(current["seconds"] - previous["seconds"] - 0.2) >= 0.001
    ):
        return None
    if (
        current.get("applied_frame") != current["frame"]
        or current.get("previous_ok") is not True
        or current.get("applied_tool") != "sequence"
        or current.get("receipt_error")
        or current.get("dropped")
    ):
        return None
    keys = current.get("held")
    if not isinstance(keys, list) or any(k not in ("a", "d", "w", "s") for k in keys):
        return None
    if (
        len(keys) != len(set(keys))
        or {"a", "d"} <= set(keys)
        or {"w", "s"} <= set(keys)
    ):
        return None
    now = current["ship"]
    observed = [n - p for n, p in zip(now, previous["ship"])]
    if math.hypot(*observed) > 15:
        return None
    direction = (
        int("d" in keys) - int("a" in keys),
        int("s" in keys) - int("w" in keys),
    )
    norm = math.hypot(*direction) or 1.0
    return (
        [n + d for n, d in zip(now, observed)],
        [n + 0.25 * d + 7.5 * k / norm for n, d, k in zip(now, observed, direction)],
    )


def read_episode(folder):
    with gzip.open(folder / "readings.jsonl.gz", "rt") as f:
        rows = list(map(json.loads, f))
    harness = json.loads((folder / "harness.json").read_text())
    assert (
        harness["game"] == "asteroid_capitalist"
        and harness["status"] == "ok"
        and harness["action_error_count"] == 0
    )
    assert rows[-1]["seconds"] >= 59.5 and len(rows) == harness["steps"]
    assert all(r["previous_ok"] is not False and not r["dropped"] for r in rows)
    assert all(b["frame"] > a["frame"] for a, b in pairwise(rows))
    verify_pixels(folder, rows)
    by_frame = {r["frame"]: r for r in rows}
    for item in json.loads((folder / "originals.json").read_text()):
        jpeg = (folder / item["file"]).read_bytes()
        row = by_frame[item["frame"]]
        assert hashlib.sha256(jpeg).hexdigest() == row[item["hash_field"]]
        assert (
            locate_ship(*movement_masks(jpeg))
            == row["ship" if item["hash_field"] == "sha256" else "middle"]
        )
        if item["hash_field"] == "sha256":
            hud = read_panel(pictured_panel(jpeg))
            assert all(hud.get(k) == row.get(k) for k in ("cash", "ships"))
    acknowledgments = 0
    for p, c in pairwise(rows):
        if (
            c["frame"] - p["frame"] == 4
            and c["applied_tool"] == "sequence"
            and c["previous_ok"]
            and c["applied_frame"] == c["frame"]
            and p["action"] == "sequence"
        ):
            assert sorted(c["held"]) == sorted(p["keys"])
            acknowledgments += 1
    errors = []
    for prev, cur, nxt in zip(rows, rows[1:], rows[2:]):
        pred = estimates(prev, cur)
        if (
            pred is None
            or nxt["frame"] - cur["frame"] != 4
            or abs(nxt["seconds"] - cur["seconds"] - 0.2) >= 0.001
        ):
            continue
        if (
            any(r.get("ships") is None for r in (prev, cur, nxt))
            or len({r["ships"] for r in (prev, cur, nxt)}) != 1
        ):
            continue
        future = nxt.get("ship")
        if future is None or math.dist(cur["ship"], future) > 15:
            continue
        errors.append((math.dist(pred[0], future), math.dist(pred[1], future)))
    assert errors and acknowledgments
    medians = [round(statistics.median(e[i] for e in errors), 3) for i in (0, 1)]
    cash = confirmed_flight_earnings(rows)["confirmed_dollars"]
    assert type(cash) is int
    read = {
        "cash": cash,
        "turns": len(rows),
        "frames_seen": harness["frames_seen"],
        "inputs_reconciled": acknowledgments,
        "timestamps_scored": len(errors),
        "median_error_px": medians,
        "policy_median_ms": round(statistics.median(r["policy_ms"] for r in rows), 3),
    }
    return by_frame, errors, read


def summarize(root):
    pairs = []
    errors = {side: [] for side in SIDES}
    starts = []
    for seed in SEEDS:
        traces = {}
        result = {}
        for side in SIDES:
            traces[side], e, result[side] = read_episode(root / str(seed) / side)
            errors[side].extend(e)
        a, b = traces["base"], traces["variant"]
        common = sorted(a.keys() & b.keys())
        assert common and a[common[0]]["sha256"] == b[common[0]]["sha256"]
        starts.append(a[common[0]]["sha256"])
        endpoints = [
            f
            for f in common
            if all(
                type(t[f].get("ships")) is int and type(t[f].get("cash")) is int
                for t in (a, b)
            )
        ]
        end = max(endpoints)
        assert min(a[end]["seconds"], b[end]["seconds"]) >= 59.0
        for side in SIDES:
            result[side]["ships"] = traces[side][end]["ships"]
        diff = next(
            (
                f
                for f in common
                if a[f]["sha256"] == b[f]["sha256"] and a[f]["keys"] != b[f]["keys"]
            ),
            None,
        )
        pairs.append(
            {
                "seed": seed,
                "common_last_hud_s": a[end]["seconds"],
                **result,
                "first_equal_picture_changed_keys": diff,
                "requested_keys": (
                    [a[diff]["keys"], b[diff]["keys"]] if diff is not None else None
                ),
            }
        )
    totals = {
        side: {
            k: sum(pair[side][k] for pair in pairs)
            for k in (
                "cash",
                "ships",
                "turns",
                "inputs_reconciled",
                "timestamps_scored",
            )
        }
        for side in SIDES
    }
    med = {
        side: [round(statistics.median(e[i] for e in errors[side]), 3) for i in (0, 1)]
        for side in SIDES
    }
    gates = {
        "total_cash": totals["variant"]["cash"] > totals["base"]["cash"],
        "two_cash_wins": sum(p["variant"]["cash"] > p["base"]["cash"] for p in pairs)
        >= 2,
        "cash_floor": all(
            p["variant"]["cash"] >= 0.75 * p["base"]["cash"] for p in pairs
        ),
        "ships": totals["variant"]["ships"] >= totals["base"]["ships"],
        "improved_prediction_each_group": all(
            statistics.median(e[1] for e in errors[s])
            < statistics.median(e[0] for e in errors[s])
            for s in SIDES
        ),
    }
    return {
        "pairs": pairs,
        "distinct_seed_openings": len(set(starts)),
        "totals": totals,
        "median_error_px": med,
        "selection_conditions": gates,
        "selected": ("variant" if all(gates.values()) else "base"),
    }


if __name__ == "__main__":
    root = (
        Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("episodes")
    )
    print(json.dumps(summarize(root), indent=2))
