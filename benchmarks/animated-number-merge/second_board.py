"""Check the independent 2048 comparison against the two original game records."""

import argparse
import gzip
import itertools
import json
import zlib
from hashlib import sha256
from pathlib import Path

import polars as pl
from PIL import Image

from benchmark import IDS, RECOVERY_ID
from check import classify_move, confirmed, slide
from compare import game
from score import panel_readings, reading, templates

HERE = Path(__file__).resolve().parent
STUDY = HERE / "second-board"


def move_timing(rows):
    arrows = [i for i, row in enumerate(rows) if row["tool"] == "press_key"]
    verified = unchanged_then_unreadable = 0
    for start, end in itertools.pairwise(arrows):
        if end - start != 3:
            continue
        interval = rows[start : end + 1]
        if classify_move(interval)[0] != "verified":
            continue
        verified += 1
        unchanged_then_unreadable += (
            interval[1]["board"] == interval[0]["board"]
            and interval[2]["board"] is None
        )
    return {
        "verified_moves_with_next_arrow_after_600_ms": verified,
        "same_board_at_200_ms_unreadable_at_400_ms": unchanged_then_unreadable,
    }


def final_score(folder, rows, models):
    with Image.open(folder / "finish.jpg") as im:
        panels = panel_readings(im.crop((0, 86, 840, 145)), models)
    if len(panels) == 2 and panels[0] is not None and panels[0] == panels[1]:
        return panels[0], "two printed counters"
    assert len(panels) == 2 and panels[0] is None and panels[1] is not None
    index = max(i for i, r in enumerate(rows) if r["tool"] == "press_key")
    arrow, receipt = rows[index : index + 2]
    assert all(r["tool"] == "skip" for r in rows[index + 1 :])
    for before, following in itertools.pairwise(rows[index:]):
        assert following["frame"] == before["frame"] + 4
        assert confirmed(following["previous"], before["tool"], following["frame"])
    assert arrow["board"] is not None
    after, gain = slide(arrow["board"], arrow["key"])
    assert after != arrow["board"] and gain > 0
    previous = []
    for row in (arrow, receipt):
        photo = folder / "last-merge" / f"{row['frame']}.jpg"
        assert sha256(photo.read_bytes()).hexdigest() == row["image_sha256"]
        with Image.open(photo) as im:
            previous.append(reading(im.crop((0, 86, 840, 145)), models))
    assert previous[0] is not None and previous[0] == previous[1]
    assert previous[0] + gain == panels[1]
    return panels[
        1
    ], f"{previous[0]} + {gain} from the last acknowledged slide, confirmed by BEST"


def checked_game(folder, identity, salt, models):
    rows, result = game(folder, identity)
    record = json.loads((folder / "gateway.json").read_bytes())
    original = json.loads((folder / "gga_run_details.json").read_bytes())[
        "per_game_results"
    ][0]
    assert record["date"] == "2026-12-22"
    assert (record["seed"], record["cadence"], record["action_errors"]) == (
        original["seed"],
        original["cadence_stats"],
        original["action_errors"],
    )
    assert record["cadence"]["replies"] == len(rows)
    score, method = final_score(folder, rows, models)
    assert score == result["score"]
    result["score_evidence"] = method
    assert (
        sha256((folder / "opening.jpg").read_bytes()).hexdigest()
        == rows[0]["image_sha256"]
    )
    practice = json.loads((folder / "practice.json").read_bytes())
    assert practice["practice_date"] == record["date"]
    assert practice.get("practice_seed_salt") == salt
    assert (
        practice["notebook_sha256"] == identity and practice["seed"] == original["seed"]
    )
    assert pl.read_parquet(folder / "submission.parquet").to_dicts() == [
        practice["gateway_row"]
    ]
    result["move_timing"] = move_timing(rows)
    observed = {r["frame"] for r in rows}
    missing = sorted(set(range(4, 7200, 4)) - observed)
    clock = practice["decision_grid"]
    assert len(missing) == clock["unobserved_points"]
    result["missing_frames"] = missing
    result["gap_receipts"] = clock["gap_receipts"]
    return rows, result


def report():
    results, journals, repeats = {}, {}, {}
    models = templates()
    salt = "2026-12-22"
    previous = json.loads((HERE / "gateway.json").read_bytes())
    with gzip.open(HERE / "boards.jsonl.gz", "rt") as journal:
        original_opening = json.loads(journal.readline())["board"]
    expected_seed = zlib.crc32(f"{salt}:grid-a".encode()) & 0xFFFFFFFF
    for role, identity in (("installed", IDS["installed"]), ("recovery", RECOVERY_ID)):
        journals[role], results[role] = checked_game(
            STUDY / role, identity, salt, models
        )
        assert results[role]["seed"] == expected_seed
        repeat_rows, repeats[role] = checked_game(
            STUDY / "date-only" / role, identity, None, models
        )
        assert (
            repeats[role]["seed"] == previous["seed"]
            and repeat_rows[0]["board"] == original_opening
        )
        original_folder = HERE if role == "installed" else HERE / "recovery"
        with gzip.open(original_folder / "boards.jsonl.gz", "rt") as stream:
            reference = {r["frame"]: r for r in map(json.loads, stream)}
        paired = [
            (r, reference[r["frame"]]) for r in repeat_rows if r["frame"] in reference
        ]
        repeats[role]["compared_with_first_date"] = {
            "common_turns": len(paired),
            "identical_pictures": sum(
                a["image_sha256"] == b["image_sha256"] for a, b in paired
            ),
            "identical_controls": sum(
                (a["tool"], a["params"]) == (b["tool"], b["params"]) for a, b in paired
            ),
        }
    control, repair = journals["installed"], journals["recovery"]
    board = control[0]["board"]
    assert board and board == repair[0]["board"] and board != original_opening
    assert (
        previous["seed"] != results["installed"]["seed"] == results["recovery"]["seed"]
    )
    control_frames = {r["frame"]: r for r in control}
    live_pairs = [
        (control_frames[r["frame"]], r) for r in repair if r["frame"] in control_frames
    ]
    first_picture = next(
        (a["frame"] for a, b in live_pairs if a["image_sha256"] != b["image_sha256"]),
        None,
    )
    first_choice = next(
        (
            (a, b)
            for a, b in live_pairs
            if (a["tool"], a["params"]) != (b["tool"], b["params"])
        ),
        None,
    )
    first_live_choice = None
    if first_choice:
        a, b = first_choice
        first_live_choice = {
            "frame": a["frame"],
            "seconds": a["seconds"],
            "same_picture": a["image_sha256"] == b["image_sha256"],
            "installed": [a["tool"], a["params"]],
            "recovery": [b["tool"], b["params"]],
        }

    crossplay = json.loads((STUDY / "identical-inputs.json").read_bytes())
    for recorded_role, rows in journals.items():
        for player in ("installed", "recovery"):
            replay = crossplay[recorded_role][player]
            matched, change = replay["matching_prefix"], replay["first_change"]
            if change is None:
                assert matched == len(rows)
            else:
                assert player != recorded_role and 0 <= matched < len(rows)
                row = rows[matched]
                assert (change["picture"], change["seconds"], change["frame"]) == (
                    row["image_sha256"],
                    row["seconds"],
                    row["frame"],
                )
                assert (
                    change["recorded"]
                    == [row["tool"], row["params"]]
                    != change["replayed"]
                )

    trace = json.loads((STUDY / "recovery/confirmed-grids.json").read_bytes())
    assert trace["matched_live_turns"] == len(repair)
    assert trace["restored_grids"] == len(trace["events"])
    by_frame = {r["frame"]: r for r in repair}
    for event in trace["events"]:
        row = by_frame[event["frame"]]
        assert (event["image"], event["tool"], event["params"]) == (
            row["image_sha256"],
            row["tool"],
            row["params"],
        )
    criteria = {
        "higher_pictured_score": results["recovery"]["score"]
        > results["installed"]["score"],
        "confirmed_recovery": trace["restored_grids"] > 0,
        "complete_games": all(r["complete"] for r in results.values()),
        "clean_controls": all(r["clean_controls"] for r in results.values()),
        "replayed_every_repaired_control": (
            trace["matched_live_turns"]
            == crossplay["recovery"]["recovery"]["matching_prefix"]
            == 1799
        ),
    }
    return {
        **results,
        "date_only_repeats": repeats,
        "opening_board": board,
        "identical_opening_jpegs": control[0]["image_sha256"]
        == repair[0]["image_sha256"],
        "restored_grids": trace["restored_grids"],
        "first_different_live_picture": first_picture,
        "first_different_live_control": first_live_choice,
        "selection_criteria": criteria,
        "cleared_game_criteria": all(criteria.values()),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = report()
    if args.check:
        assert result == json.loads((STUDY / "comparison.json").read_bytes())
        tests = json.loads((STUDY / "source-tests.json").read_bytes())
        selected = json.loads((STUDY / "selection.json").read_bytes())
        assert (
            tests["success"]
            and tests["skipped"] == 0
            and tests["notebook"] == RECOVERY_ID
        )
        assert tests["tests"] == 412 and selected["source_tests"] == tests["tests"]
        assert (
            selected["comparison_sha256"]
            == sha256((STUDY / "comparison.json").read_bytes()).hexdigest()
        )
        assert (
            selected["tests_sha256"]
            == sha256((STUDY / "source-tests.json").read_bytes()).hexdigest()
        )
        assert selected["installed_repair"] == result["cleared_game_criteria"]
        assert selected["selected"] == (
            RECOVERY_ID if selected["installed_repair"] else IDS["installed"]
        )
    print(json.dumps(result, indent=2))
