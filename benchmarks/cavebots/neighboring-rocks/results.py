"""Reconcile both layouts with the live repeat and the frozen acceptance tests."""

import argparse
import gzip
import json
from pathlib import Path

from compact import check, read
from opening_boards import differences

HERE = Path(__file__).resolve().parent


def rows(study):
    return [
        json.loads(line)
        for line in gzip.decompress(
            (study / "turns.jsonl.gz").read_bytes()
        ).splitlines()
    ]


def game(study):
    counts = check(study)
    survey = read(study / "survey.json")
    practice = read(study / "practice.json")
    points = [c for c in survey["clicks"] if c["acknowledged"]]
    full = [c for c in points if c["known"] == 4 and not c["edge"]]
    return dict(
        counts,
        day=survey["day"],
        seed=survey["seed"],
        dig_requests=len(points),
        four_neighbors=len(full),
        four_and_dug=sum(c["outcome"] == "dug" for c in full),
        four_and_refused=sum(c["outcome"] == "refused" for c in full),
        pictured_refusals=sum(c["outcome"] == "refused" for c in points),
        paid_buildings=len(practice["cave_builds"]["verified"]),
        continuous_battle_s=practice["cave_survival"]["best_battle_hud_interval"][
            "duration_s"
        ],
    )


def report():
    study = {name: game(HERE / name) for name in ("september", "may", "live-repeat")}
    old, new = rows(HERE / "september"), rows(HERE / "live-repeat")
    controls = sum(
        (a["frame"], a["tool"], a["params"]) == (b["frame"], b["tool"], b["params"])
        for a, b in zip(old, new, strict=True)
    )

    def reported(turns):
        return {
            event["click_frame"]: row["frame"]
            for row in turns
            if (event := row.get("dig_outcome", {})).get("outcome") == "excavated"
        }

    original_times, live_times = reported(old), reported(new)
    assert original_times.keys() <= live_times.keys()
    latency = [
        {
            "click_frame": frame,
            "original_confirmation": previous,
            "live_confirmation": live_times[frame],
            "seconds_saved": (previous - live_times[frame]) / 20,
        }
        for frame, previous in original_times.items()
    ]
    pictures = sum(
        a["image_sha256"] == b["image_sha256"] for a, b in zip(old, new, strict=True)
    )
    assert study["september"]["day"] == study["live-repeat"]["day"] == "2026-09-06"
    assert study["september"]["seed"] == study["live-repeat"]["seed"]
    layout = differences(HERE)
    assert layout
    assert study["may"]["day"] == "2026-05-14"
    eligible = (
        study["september"]["four_and_refused"] > 0
        and not study["september"]["four_and_dug"]
    )
    qualified = (
        controls == len(old)
        and study["live-repeat"]["new"] > 0
        and sum(study[k]["new"] for k in ("may", "september")) > 0
    )
    return {
        "games": study,
        "different_opening_tiles": layout,
        "repeat_matching_controls": controls,
        "original_dig_confirmation_times": latency,
        "repeat_matching_decision_pictures": pictures,
        "targeting_eligible": eligible,
        "practice_recorder_qualified": qualified,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    result = report()
    if args.check:
        assert result == read(HERE / "results.json")
    print(json.dumps(result, indent=2))
