"""Verify the frozen notebook's first qualification games from the organizer archives."""
import argparse
import gzip
from hashlib import sha256
from io import BytesIO
from itertools import pairwise
import json
from pathlib import Path
from runpy import run_path
import sys

from PIL import Image

HERE = Path(__file__).resolve().parent
QUALIFICATION = HERE.parents[5] / "qualification"
sys.path.insert(0, str(QUALIFICATION))
PAIR = run_path(str(QUALIFICATION / "check.py"))
POINTS = run_path(str(HERE.parents[2] / "late-return" / "verify_run.py"))
SCHEDULE = run_path(str(HERE / "games.py"))


def read_json(path):
    return json.loads(path.read_bytes())


def audit_game(run):
    summary, rows, files, _ = run
    game = json.loads(files["practice.json"])
    detail, = json.loads(files["gga_run_details.json"])["per_game_results"]
    cadence = detail["cadence_stats"]
    assert detail["game_id"] == "blarglike" and detail["steps"] == cadence["replies"] == len(rows)
    controls = {
        "participant_errors": summary["errors"],
        "action_errors": detail["action_errors"],
        "refused": cadence["refused"],
        "replaced": cadence["replaced"],
        "dropped": cadence["dropped"],
        "bad_acknowledgements": sum(
            not POINTS["receipt"](after, before) for before, after in pairwise(rows.values())
        ),
    }
    assert detail["dropped"] == controls["dropped"] == summary["dropped"]
    summary["controls"] = controls
    summary["full_and_clean"] = summary["full_and_clean"] and not any(controls.values())
    first = game["maze_attempts"][0]
    assert first["origin"] == "first_opening"
    summary["first_life_peak"] = POINTS["checked_point"](files, first["peak"], rows)
    peak = game["practice_score"]
    assert peak["value"] == summary["peak"]["score"] and peak["evidence"] == "attempt_hud"
    assert POINTS["checked_point"](files, peak["picture"], rows)["score"] == peak["value"]


def pictured_attempts(run):
    summary, rows, files, _ = run
    attempts = []
    for attempt in json.loads(files["practice.json"])["maze_attempts"]:
        life = {k: attempt[k] for k in ("ordinal", "origin", "status")}
        for field in ("opening", "peak", "depletion"):
            point = attempt[field]
            if point is None:
                life[field] = None
                continue
            jpeg = files[point["image"]]
            row = rows[point["frame"]]
            assert sha256(jpeg).hexdigest() == row["image_sha256"] == point["sha256"]
            with Image.open(BytesIO(jpeg)) as screen:
                hud = POINTS["counters"](screen.convert("RGB"))
            assert hud and hud == {key: point[key] for key in hud}
            if row.get("hud") is not None:
                assert row["hud"] == hud
            life[field] = dict(frame=point["frame"], **hud)
        attempts.append(life)
    assert len(attempts) == summary["lives"]
    assert max(life["peak"]["score"] for life in attempts) == summary["peak"]["score"]
    return attempts


def matching_turns(left, right):
    return sum(
        left[f]["image_sha256"] == right[f]["image_sha256"]
        and POINTS["choice"](left[f]) == POINTS["choice"](right[f])
        for f in left.keys() & right.keys()
    )


def april_reference(day, games):
    study = HERE.parents[3]
    build = read_json(study / "identity.json")
    ids = dict(candidate=build["candidate"], candidate_agent=build["candidate_sources"]["agent.py"])
    old, previous, _, _ = PAIR["maze_run"]("april", "candidate", day, folder=study / "mac",
                                           identities=ids, allow_first_floor_pair=True)
    reference = {"notebook": ids["candidate"], "peak": old["peak"]}
    for role, (summary, rows, _, _) in games.items():
        assert old["seed"] == summary["seed"] and old["opening_walls_sha256"] == summary["opening_walls_sha256"]
        comparison = PAIR["forks"](previous, rows)
        reference[role] = dict(score_difference=summary["peak"]["score"] - old["peak"]["score"],
                               matching_pictures_and_actions=matching_turns(previous, rows),
                               identical_prefix=comparison["identical_prefix"],
                               first_changed_reply_on_shared_picture=comparison["first_changed_reply_on_shared_picture"])
    return reference


def compare(label, records=HERE, *, ids=None, include_attempts=False):
    day, minimum = SCHEDULE["BOARDS"][label]
    if ids is None:
        ids = SCHEDULE["identities"]()
    games = {}
    for role in ("parent", "candidate"):
        run = PAIR["maze_run"](f"{label}-{role}", role, day, folder=records,
                               identities=ids, allow_first_floor_pair=True)
        audit_game(run)
        if include_attempts:
            run[0]["attempts"] = pictured_attempts(run)
        games[role] = run
    candidate_first = SCHEDULE["roles"](label)[0] == "candidate"
    result = PAIR["compare_runs"](day, candidate_first, games["parent"], games["candidate"],
                                  include_prefix_timings=True)
    left, right = games["parent"][1], games["candidate"][1]
    result["matching_pictures_and_actions"] = matching_turns(left, right)
    result["registered_minimum"] = minimum
    peak = result["candidate"]["peak"]["score"]
    result["passed"] = (result["passed"] and (minimum is None or peak >= minimum)
                        and result["selected"]["game_seconds"] == 600)
    if label == "april-regression":
        result["earlier_april_high"] = april_reference(day, games)
    elif label in ("april-17", "september-regression"):
        original = run_path(str(HERE / "references.py"))
        reference_board = "april" if label == "april-17" else "september"
        reference = original["check_board"](reference_board)
        recorded = json.loads(gzip.decompress((original["FOLDERS"][reference_board] / "run.json.gz").read_bytes()))
        prior_rows = {r["frame"]: r for r in recorded["turns"]}
        assert reference["date"] == day and reference["peak"]["score"] == minimum
        for role, (_, rows, files, _) in games.items():
            opening = json.loads(files["practice.json"])["maze_attempts"][0]["opening"]
            picture = files[opening["image"]]
            assert sha256(picture).hexdigest() == opening["sha256"] == rows[opening["frame"]]["image_sha256"]
            assert POINTS["printed_date"](BytesIO(picture)) == day
            board, _ = POINTS["read_picture"](BytesIO(picture))
            mask = "".join("#" if tile == "#" else "." for tile in board)
            assert sha256(mask.encode()).hexdigest() == reference["opening_walls_sha256"]
            result.setdefault("original_reference", {})[role] = dict(
                same_opening_jpeg=opening["sha256"] == reference["opening"],
                matching_pictures_and_actions=matching_turns(prior_rows, rows),
                productive_inputs=original["observed_inputs"](rows, reference))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("board", choices=SCHEDULE["BOARDS"])
    parser.add_argument("--records", type=Path, default=HERE)
    args = parser.parse_args()
    print(json.dumps(compare(args.board, args.records), indent=2))
