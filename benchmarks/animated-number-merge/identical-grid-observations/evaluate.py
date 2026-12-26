"""Evaluate the registered tests against the two frozen notebooks."""

import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
PARENT = HERE.parents[1] / "worded-game-starts/direction-bindings/sentences"
CASES = {
    "opening": 149,
    "crowded-a": 448,
    "crowded-b": 449,
    "unseen-1": 149,
    "unseen-2": 149,
}
ROLES = ("previous", "trial")


def read(path):
    return json.loads(path.read_bytes())


def archived(root, pins):
    rows = {}
    for case, turns in CASES.items():
        report = read(root / case / "result.json")
        exact = report["exact"]
        assert exact["identical_decisions"] == turns
        checked = report["checked"]
        assert (
            checked["previous"]["response_digest"]
            == checked["trial"]["response_digest"]
        )
        assert len(report["timing_pairs"]) == 6
        for role in ROLES:
            pin, audit = pins[role], checked[role]
            assert (audit["agent"], audit["notebook"]) == (
                pin["agent"],
                pin["notebook"],
            )
            assert audit["turns"] == audit["matches_live"] == turns
            assert audit["searches"] + audit["reused"] == exact["grid_requests"]
            for timing in ("cpu_ms", "wall_ms", "first_reply_ms"):
                assert (
                    median(pair[role][timing] for pair in report["timing_pairs"])
                    == report["medians"][role][timing]
                )
            assert all(
                pair[role]["response_digest"] == audit["response_digest"]
                for pair in report["timing_pairs"]
            )
        assert checked["trial"]["peak_sample_bytes"] <= 256 * 1024
        m = report["medians"]
        rows[case] = {
            **exact,
            "previous_searches": checked["previous"]["searches"],
            "trial_searches": checked["trial"]["searches"],
            "reused": checked["trial"]["reused"],
            "peak_bytes": checked["trial"]["peak_sample_bytes"],
            "medians": m,
            "percent_less_cpu": 100
            * (1 - m["trial"]["cpu_ms"] / m["previous"]["cpu_ms"]),
        }
    return rows


def fresh(root, pins):
    pairs = []
    for seed in ("1", "2"):
        pair = {}
        for role in ROLES:
            target = root / f"seed-{seed}-{role}"
            row = read(target / "result.json")
            timeline = read(target / "timeline.json")
            assert row["notebook"] == pins[role]["notebook"] and row["seconds"] == 30
            assert (
                timeline[0]["picture"] == row["opening"]
                and len(timeline) == row["replies"]
            )
            assert row["missing"] == sorted(
                set(range(4, 600, 4)) - {r["frame"] for r in timeline}
            )
            outcomes = row["moves"]["move_outcomes"]
            assert sum(row["keys"].values()) == sum(outcomes.values())
            pair[role] = dict(
                seed=row["seed"],
                opening=row["opening"],
                replies=row["replies"],
                missing=row["missing"],
                errors=row["errors"],
                keypresses=sum(row["keys"].values()),
                outcomes=outcomes,
                verified=outcomes.get("verified", 0),
                highest_agreeing_counters=row["highest_agreeing_counters"],
                gateway_score=row["gateway_row"]["score"],
            )
        a, b = pair.values()
        assert a["opening"] == b["opening"] and a["seed"] == b["seed"]
        pairs.append(pair)
    assert pairs[0]["trial"]["seed"] != pairs[1]["trial"]["seed"]
    return pairs


def evaluate(root, host):
    pins = {
        role: read(folder / "package.json")
        for role, folder in zip(ROLES, (PARENT, HERE))
    }
    rows = archived(root, pins)
    games = fresh(root, pins)
    totals = {
        role: sum(
            rows[case]["medians"][role]["cpu_ms"]
            for case in ("opening", "crowded-a", "crowded-b")
        )
        for role in ROLES
    }
    savings = 100 * (1 - totals["trial"] / totals["previous"])
    timing = dict(
        original_three_saved_ten_percent=savings >= 10,
        one_unseen_saved_five_percent=max(
            rows[case]["percent_less_cpu"] for case in ("unseen-1", "unseen-2")
        )
        >= 5,
        none_more_than_three_percent_slower=min(
            r["percent_less_cpu"] for r in rows.values()
        )
        >= -3,
    )
    live = dict(
        all_calls_answered=all(
            not pair["trial"]["missing"] and not any(pair["trial"]["errors"].values())
            for pair in games
        ),
        verified_moves_held=all(
            pair["trial"]["verified"] >= pair["previous"]["verified"] for pair in games
        ),
        pictured_points_held=all(
            pair["trial"]["highest_agreeing_counters"][1]
            >= pair["previous"]["highest_agreeing_counters"][1]
            for pair in games
        ),
    )
    return dict(
        host=host,
        archived=rows,
        fresh=games,
        original_three_percent_less_cpu=savings,
        timing_criteria=timing,
        live_criteria=live,
        passes_timing_and_live=all(timing.values()) and all(live.values()),
    )


if __name__ == "__main__":
    root, host, output = sys.argv[1:]
    report = evaluate(Path(root), host)
    Path(output).write_text(json.dumps(report, indent=2) + "\n")
    print(report["timing_criteria"], report["live_criteria"])
