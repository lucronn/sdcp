"""Recompute the twelve-minute comparison and the previously registered selection."""

import argparse
import gzip
import json
import sys
from collections import Counter
from hashlib import sha256
from math import ceil
from pathlib import Path
from statistics import median

import numpy as np
from banner import MESSAGE_BOX, label, models
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parents[1])]
from benchmark import RECOVERY_ID
from check import confirmed, summarize
from compare import game
from frozen import EARLY_ID
from outcomes import judge
from pictures import corroborated_merge, first_fading_picture
from score import panel_readings, templates
from verify import compare_choices, matching_arrows, read


def photograph(folder, reference):
    file = folder / "evidence" / f"{reference['frame']}.jpg"
    assert sha256(file.read_bytes()).hexdigest() == reference["image"]
    assert reference["seconds"] == reference["frame"] / 20
    return file


def reply_timings(rows):
    times = sorted(r["relay_ms"] for r in rows)
    if not times:
        return None
    return {
        "count": len(times),
        "median_ms": round(median(times), 3),
        "p95_ms": round(times[ceil(0.95 * len(times)) - 1], 3),
        "max_ms": round(times[-1], 3),
    }


def check_game(role, identity, letters, digits):
    folder = HERE / role
    rows, result = game(folder, identity, seconds=720)
    pictures = read(folder, "pictured.json")
    gateway = read(folder, "gateway.json")
    details = read(folder, "gga_run_details.json")["per_game_results"][0]
    practice = read(folder, "practice.json")
    assert practice["practice_date"] == practice["practice_seed_salt"] == "2026-12-24"
    assert gateway["seed"] == details["seed"] == practice["seed"]
    assert (
        gateway["cadence"] == details["cadence_stats"]
        and gateway["action_errors"] == details["action_errors"]
    )
    assert gateway["cadence"]["replies"] == len(rows)
    assert (
        sha256((folder / "opening.jpg").read_bytes()).hexdigest()
        == rows[0]["image_sha256"]
    )
    assert gateway["raw_score"] is None and details["score"] is None
    assert read(folder, "moves.json") == json.loads(json.dumps(summarize(rows, 720)))
    assert not pictures["decreasing_decision_reads"]
    assert pictures["distinct_jpegs"] == gateway["distinct_jpegs"]
    assert read(folder, "exact-replay.json") == {
        "matching_prefix": len(rows),
        "first_change": None,
    }
    result["exact_replay"] = True
    by_frame = {r["frame"]: r for r in rows}
    for point in ("six_minutes", "finish"):
        sample = pictures[point]
        assert sample["frame"] == (
            7196 if point == "six_minutes" else pictures["last_frame"]
        ) or (
            point == "six_minutes"
            and sample["frame"] < 7196
            and 7196 in pictures["absent_camera_frames"]
        )
        with Image.open(photograph(folder, sample)) as im:
            panels = panel_readings(im.crop((0, 86, 840, 145)), digits)
        assert panels == sample["panels"]
        if sample["method"] == "SCORE and BEST":
            assert panels == [sample["score"]] * 2 and sample["score"] is not None
        elif sample["method"] == "BEST between equal printed SCORE and BEST readings":
            left, right = sample["support"]
            assert (
                left["frame"] < sample["frame"] < right["frame"]
                and panels[1] == sample["score"]
            )
            for ref in (left, right):
                with Image.open(photograph(folder, ref)) as im:
                    assert (
                        panel_readings(im.crop((0, 86, 840, 145)), digits)
                        == [sample["score"]] * 2
                    )
        elif sample["method"] == "BEST and the last acknowledged scoring slide":
            values = {}
            for ref in sample["support"]:
                with Image.open(photograph(folder, ref)) as im:
                    v = panel_readings(im.crop((0, 86, 840, 145)), digits)
                assert len(v) == 2 and v[0] == v[1] and v[0] is not None
                assert by_frame[ref["frame"]]["image_sha256"] == ref["image"]
                values[ref["frame"]] = v[0]
            assert panels[1] == sample["score"]
            assert corroborated_merge(
                by_frame, sample["frame"], panels[1], values.get
            ) == min(values)
        else:
            assert sample["score"] is None
        when = sample["first_equal_score"]
        if when:
            with Image.open(photograph(folder, when)) as im:
                assert (
                    panel_readings(im.crop((0, 86, 840, 145)), digits)
                    == [sample["score"]] * 2
                )
            assert by_frame[when["frame"]]["image_sha256"] == when["image"]
    assert result["score"] == pictures["finish"]["score"]
    for kind, first in pictures["first_messages"].items():
        f = first["frame"]
        printed = {}
        crops = {}
        for ref in first["surrounding_pictures"]:
            with Image.open(photograph(folder, ref)) as im:
                printed[ref["frame"]] = label(im, letters)
                crops[ref["frame"]] = np.asarray(im.crop(MESSAGE_BOX).convert("L"))
            if ref["frame"] in by_frame:
                assert by_frame[ref["frame"]]["image_sha256"] == ref["image"]
        assert printed[f] == printed[f + 1] == kind and printed.get(f - 1) != kind
        fade = first_fading_picture(f, crops.get)
        if fade is None:
            assert first["first_fade"] is None
        else:
            assert first["first_fade"]["frame"] == fade
            photograph(folder, first["first_fade"])
        with Image.open(photograph(folder, first)) as im:
            assert label(im, letters) == kind
    assert result["won"] == ("win" in pictures["first_messages"])
    other = read(folder, "other-player.json")
    change = other["first_change"]
    if change is None:
        assert other["matching_prefix"] == len(rows)
    else:
        row = rows[other["matching_prefix"]]
        assert (
            change["frame"] == row["frame"] and change["picture"] == row["image_sha256"]
        )
        assert change["recorded"] == [row["tool"], row["params"]]
        assert change["recorded"] != change["replayed"]
    for value, ref in pictures["score_thresholds"].items():
        with Image.open(photograph(folder, ref)) as im:
            assert panel_readings(im.crop((0, 86, 840, 145)), digits) == [
                ref["score"]
            ] * 2 and ref["score"] >= int(value)
    result.update(
        six_minute_score=pictures["six_minutes"]["score"],
        first_reached_six_minute_score=(
            pictures["six_minutes"]["first_equal_score"] or {}
        ).get("seconds"),
        thresholds={k: v["seconds"] for k, v in pictures["score_thresholds"].items()},
        first_messages={k: v["seconds"] for k, v in pictures["first_messages"].items()},
        first_fades={
            k: v["first_fade"]["seconds"]
            for k, v in pictures["first_messages"].items()
            if v["first_fade"]
        },
        missing_decisions=read(folder, "moves.json")["missing_frames"],
    )
    return by_frame, result


def report():
    letters, digits = models(), templates()
    grid, control = check_game("recovery", RECOVERY_ID, letters, digits)
    early, trial = check_game("early", EARLY_ID, letters, digits)
    assert trial["seed"] == control["seed"]
    opening = early[min(early)]["image_sha256"]
    assert opening == grid[min(grid)]["image_sha256"]
    first_board = early[min(early)]["board"]
    assert first_board is not None and first_board == grid[min(grid)]["board"]
    old_openings = []
    for folder in (
        HERE.parents[1],
        HERE.parents[1] / "second-board/recovery",
        HERE.parent / "recovery",
    ):
        with gzip.open(folder / "boards.jsonl.gz", "rt") as stream:
            old_openings.append(json.loads(next(stream))["board"])
        assert (
            opening != read(folder, "moves.json")["first_picture"]
            and trial["seed"] != read(folder, "gateway.json")["seed"]
        )
    trace = read(HERE / "early", "early-arrows.json")
    outcomes = read(HERE / "early", "outcomes.json")
    assert not trace["shadow"] and trace["matched_controls"] == len(early)
    for event, outcome in zip(trace["events"], outcomes, strict=True):
        f = event["frame"]
        assert (
            f == outcome["frame"]
            and event["arrow"] == early[f]["key"]
            and event["picture"] == early[f]["image_sha256"]
        )
        assert outcome["acknowledged"] == (
            f + 4 in early and confirmed(early[f + 4]["previous"], "press_key", f + 4)
        )
        assert (
            judge(
                event,
                outcome["consecutive_readings"],
                outcome["unbroken_evidence"],
                outcome["last_checked"],
            )
            == outcome["outcome"]
        )
    counts = Counter(r["outcome"] for r in outcomes)
    ack = sum(r["acknowledged"] for r in outcomes)
    c, e = control["six_minute_score"], trial["six_minute_score"]
    t0, t1 = (
        control["first_reached_six_minute_score"],
        trial["first_reached_six_minute_score"],
    )
    six = (
        c is not None
        and e is not None
        and (e > c or e == c and t0 is not None and t1 is not None and t1 < t0)
    )
    win_clock = (
        "first_fades"
        if all("win" in r["first_fades"] for r in (control, trial))
        else "first_messages"
    )
    if control["won"]:
        full = trial["won"] and trial[win_clock]["win"] <= control[win_clock]["win"]
    elif trial["won"]:
        full = True
    else:
        full = (
            trial["score"] is not None
            and control["score"] is not None
            and trial["score"] >= control["score"]
        )
    tests = read(HERE, "source-tests.json")
    criteria = {
        "six_minute_improvement": six,
        "twelve_minute_outcome": full,
        "ten_acknowledged_early_arrows": ack >= 10,
        "ten_legal_pictured_outcomes": counts["both slides pictured"] >= 10,
        "zero_contradicted_clear_outcomes": not (
            counts["incompatible settled endpoint"]
            + counts["only an earlier board pictured"]
        ),
        "both_complete_and_clean": all(
            r["complete"] and r["clean_controls"] for r in (trial, control)
        ),
        "both_exact_replays": control["exact_replay"] and trial["exact_replay"],
        "both_source_suites": all(
            tests[r]["passed"]
            and tests[r]["skipped"] == 0
            and tests[r]["tests"] == n
            and tests[r]["notebook"] == identity
            for r, n, identity in (
                ("early", 416, EARLY_ID),
                ("recovery", 412, RECOVERY_ID),
            )
        ),
    }
    return {
        "opening_board": first_board,
        "different_from_previous_openings": all(
            first_board != old for old in old_openings
        ),
        "recovery": control,
        "early": trial,
        "acknowledged_early_arrows": ack,
        "reply_times": {
            "grid": reply_timings(grid.values()),
            "early": reply_timings(early.values()),
            "early_arrows": reply_timings(early[e["frame"]] for e in trace["events"]),
        },
        "pictured_outcomes": dict(counts),
        "win_comparison_clock": win_clock if control["won"] and trial["won"] else None,
        "first_different_control": compare_choices(grid, early),
        "arrow_sequence": matching_arrows(grid, early),
        "selection_criteria": criteria,
        "selected": EARLY_ID if all(criteria.values()) else RECOVERY_ID,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    options = parser.parse_args()
    result = report()
    if options.check:
        assert result == read(HERE, "comparison.json")
        selected = read(HERE, "selection.json")
        assert selected["host"] == "Mac" and selected["selected"] == result["selected"]
        assert selected["previous"] == RECOVERY_ID and selected["trial"] == EARLY_ID
        assert selected["installed_early"] == all(result["selection_criteria"].values())
        assert selected["seed"] == result["early"]["seed"]
        for key, filename in (
            ("comparison_sha256", "comparison.json"),
            ("source_tests_sha256", "source-tests.json"),
        ):
            assert selected[key] == sha256((HERE / filename).read_bytes()).hexdigest()
    print(json.dumps(result, indent=2))
