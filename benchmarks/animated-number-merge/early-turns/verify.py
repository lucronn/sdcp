"""Check the three-player selection from the original receipts and visible board readings."""

import argparse
import collections
import itertools
import json
import sys
from hashlib import sha256
from pathlib import Path

from frozen import EARLY_ID
from outcomes import judge

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from benchmark import IDS, RECOVERY_ID
from check import confirmed, summarize
from compare import game
from score import templates
from second_board import final_score


def read(folder, name):
    return json.loads((folder / name).read_bytes())


def compare_choices(left, right):
    common = sorted(left.keys() & right.keys())
    for f in common:
        a, b = left[f], right[f]
        if (a["tool"], a["params"]) != (b["tool"], b["params"]):
            return {
                "frame": f,
                "seconds": f / 20,
                "left": [a["tool"], a["params"]],
                "right": [b["tool"], b["params"]],
                "identical_picture": a["image_sha256"] == b["image_sha256"],
                "matching_pictures_and_controls_before": sum(
                    left[k]["image_sha256"] == right[k]["image_sha256"]
                    for k in common
                    if k < f
                ),
            }
    return None


def same_input_timing(role, rows):
    replay = read(HERE / role, "other-player.json")
    change = replay["first_change"]
    if change is None:
        assert replay["matching_prefix"] == len(rows)
        return None
    frame = change["frame"]
    row = rows[frame]
    assert list(rows).index(frame) == replay["matching_prefix"]
    assert change["recorded"] == [row["tool"], row["params"]]
    assert change["picture"] == row["image_sha256"]
    result = dict(change)
    if (
        role == "recovery"
        and row["tool"] == "skip"
        and change["replayed"][0] == "press_key"
    ):
        following = next(
            (r for f, r in rows.items() if f > frame and r["tool"] == "press_key"), None
        )
        if following and following["params"] == change["replayed"][1]:
            result["earlier_ms_on_recovery_tape"] = (following["frame"] - frame) * 50
    return result


def matching_arrows(left, right):
    a = [r for r in left.values() if r["key"]]
    b = [r for r in right.values() if r["key"]]
    count = sum(
        1
        for _ in itertools.takewhile(
            lambda pair: pair[0]["key"] == pair[1]["key"], zip(a, b)
        )
    )
    return {
        "matching_arrow_prefix": count,
        "recovery_arrows": len(a),
        "early_arrows": len(b),
        "last_matching_recovery_frame": a[count - 1]["frame"] if count else None,
        "last_matching_early_frame": b[count - 1]["frame"] if count else None,
    }


def report():
    models = templates()
    journals, results = {}, {}
    for role, identity in (
        ("installed", IDS["installed"]),
        ("recovery", RECOVERY_ID),
        ("early", EARLY_ID),
    ):
        folder = HERE / role
        rows, info = game(folder, identity)
        receipt = read(folder, "gateway.json")
        details = read(folder, "gga_run_details.json")["per_game_results"][0]
        assert (
            receipt["date"] == "2026-12-23"
            and read(folder, "practice.json")["practice_seed_salt"] == receipt["date"]
        )
        assert (receipt["seed"], receipt["cadence"], receipt["action_errors"]) == (
            details["seed"],
            details["cadence_stats"],
            details["action_errors"],
        )
        assert receipt["cadence"]["replies"] == len(rows)
        assert info["raw_score"] is None
        assert (
            sha256((folder / "opening.jpg").read_bytes()).hexdigest()
            == rows[0]["image_sha256"]
        )
        assert read(folder, "moves.json") == json.loads(json.dumps(summarize(rows)))
        visual_score, source = final_score(folder, rows, models)
        assert info["score"] == visual_score
        info["score_evidence"] = source
        scores = read(folder, "score-readings.json")
        assert scores["decisions"] == len(rows) and not scores["decreases"]
        info["first_pictured_seconds"] = {
            str(k): (
                v["frame"] / 20
                if (v := scores["first_observed_at_or_above"].get(str(k)))
                else None
            )
            for k in (4000, 8000)
        }
        info["exact_replay"] = read(folder, "exact-replay.json") == {
            "first_change": None,
            "matching_prefix": len(rows),
        }
        assert info["exact_replay"]
        info["first_pictured_final_score"] = read(folder, "first-final-score.json")[
            "seconds"
        ]
        if info["first_pictured_final_score"] is not None:
            first = read(folder, "first-final-score.json")
            row = next(r for r in rows if r["frame"] == first["frame"])
            assert (
                row["seconds"] == first["seconds"]
                and row["image_sha256"] == first["image"]
            )
            assert first["score"] == visual_score
        results[role] = info
        journals[role] = {r["frame"]: r for r in rows}
    assert len({info["seed"] for info in results.values()}) == 1
    opening = read(HERE / "early", "moves.json")["first_picture"]
    assert all(
        read(HERE / role, "moves.json")["first_picture"] == opening for role in results
    )
    assert all(
        read(base, "moves.json")["first_picture"] != opening
        for base in (HERE.parent, HERE.parent / "second-board/recovery")
    )
    control, recovery, early = (
        results[role] for role in ("installed", "recovery", "early")
    )
    fixed = read(HERE / "recovery", "confirmed-grids.json")
    assert fixed["matched_live_turns"] == recovery["decisions"] and fixed[
        "restored_grids"
    ] == len(fixed["events"])
    source_tests = read(HERE, "source-tests.json")
    criteria = {
        "higher_pictured_score": recovery["score"] > control["score"],
        "restored_at_least_one_grid": fixed["restored_grids"] > 0,
        "complete_delivery": control["complete"] and recovery["complete"],
        "clean_controls": control["clean_controls"] and recovery["clean_controls"],
        "exact_replay": control["exact_replay"] and recovery["exact_replay"],
        "recovery_source_tests": source_tests["success"]
        and source_tests["tests"] == 412
        and source_tests["skipped"] == 0
        and source_tests["notebook"] == RECOVERY_ID,
    }
    outcomes = read(HERE / "early", "outcomes.json")
    traced = read(HERE / "early", "early-arrows.json")
    assert traced["matched_controls"] == early["decisions"] and not traced["shadow"]
    tape = journals["early"]
    for e, sample in zip(traced["events"], outcomes, strict=True):
        frame = e["frame"]
        assert sample["frame"] == frame and tape[frame]["key"] == e["arrow"]
        assert tape[frame]["image_sha256"] == e["picture"]
        assert sample["acknowledged"] == (
            frame + 4 in tape
            and confirmed(tape[frame + 4]["previous"], "press_key", frame + 4)
        )
        series = sample["consecutive_readings"]
        assert all(row["last"] > row["first"] for row in series)
        assert all(a["last"] < b["first"] for a, b in itertools.pairwise(series))
        assert sample["outcome"] == judge(
            e, series, sample["unbroken_evidence"], sample["last_checked"]
        )
    labels = collections.Counter(r["outcome"] for r in outcomes)
    acknowledged = sum(r["acknowledged"] for r in outcomes)
    sooner = (
        early["score"] == recovery["score"]
        and all(r["first_pictured_final_score"] is not None for r in (early, recovery))
        and early["first_pictured_final_score"] < recovery["first_pictured_final_score"]
    )
    early_criteria = {
        "ten_acknowledged_early_arrows": acknowledged >= 10,
        "ten_pictured_legal_outcomes": labels["both slides pictured"] >= 10,
        "zero_contradicted_clear_endpoints": not (
            labels["only an earlier board pictured"]
            + labels["incompatible settled endpoint"]
        ),
        "complete_and_clean_both_players": all(
            info["complete"] and info["clean_controls"] for info in (early, recovery)
        ),
        "higher_score_or_same_score_sooner": early["score"] > recovery["score"]
        or sooner,
    }
    return {
        **results,
        "restored_grids": fixed["restored_grids"],
        "selection_criteria": criteria,
        "cleared_game_criteria": all(criteria.values()),
        "early_criteria": early_criteria,
        "early_advanced": all(early_criteria.values()),
        "acknowledged_early_arrows": acknowledged,
        "arrow_sequence": matching_arrows(journals["recovery"], journals["early"]),
        "early_pictured_outcomes": dict(labels),
        "first_counterfactual_control": {
            role: same_input_timing(role, journals[role])
            for role in ("recovery", "early")
        },
        "first_recovery_vs_early_control": compare_choices(
            journals["recovery"], journals["early"]
        ),
        "first_installed_vs_recovery_control": compare_choices(
            journals["installed"], journals["recovery"]
        ),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    out = report()
    if parser.parse_args().check:
        assert out == read(HERE, "comparison.json")
        selected = read(HERE, "selection.json")
        assert selected["installed_repair"] == out["cleared_game_criteria"]
        assert selected["selected"] == (
            RECOVERY_ID if out["cleared_game_criteria"] else IDS["installed"]
        )
        assert (
            selected["comparison_sha256"]
            == sha256((HERE / "comparison.json").read_bytes()).hexdigest()
        )
        assert (
            selected["tests_sha256"]
            == sha256((HERE / "source-tests.json").read_bytes()).hexdigest()
        )
    print(json.dumps(out, indent=2))
