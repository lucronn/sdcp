"""Reconcile a registered ten-minute game with its earlier high on the same board."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
TRIAL = run_path(str(HERE.parent / "check.py"))
PREVIOUS = run_path(str(HERE.parents[1] / "verify.py"))
POINTS = TRIAL["POINTS"]
BOARDS = run_path(str(HERE.parent / "remaining_games.py"))["BOARDS"]


def check(board, records=HERE):
    day, threshold = BOARDS[board]
    ids = json.loads((HERE.parent / "identity.json").read_bytes())
    old_ids = json.loads((HERE.parents[1] / "identity.json").read_bytes())
    assert ids["parent"] == old_ids["candidate"]
    old_job = json.loads((HERE.parents[1] / f"{board}.job.json").read_bytes())
    assert (old_job["label"], old_job["host"], old_job["date"], old_job["notebook"], old_job["exit"]) == (
        board, "mac", day, ids["parent"], 0)
    assert old_job["start_ns"] < old_job["end_ns"]
    old_files = POINTS["load_archive"](HERE.parents[1] / f"{board}.tar.xz")
    stats, old_game, old_rows = PREVIOUS["PREVIOUS"]["summary"](old_files, ids["parent"], day)
    assert old_game["source_sha256"] == old_ids["agent_sha256"]
    assert stats["clean"] and stats["turns"] == 2999 and stats["peak"]["score"] == threshold
    ref = dict(full_and_clean=stats["clean"], game_seconds=stats["game_seconds"], seed=old_game["seed"],
               opening_walls_sha256=sha256(old_game["opening_layout"]["walls"].encode()).hexdigest(),
               peak=stats["peak"], first_life_peak=stats["first_life"]["peak"])
    new = TRIAL["read"]("detour-" + board, "candidate", day, records,
                        {"candidate": ids["candidate"], "candidate_agent": ids["agent_sha256"]})
    summary, rows, files, job = new
    comparison = TRIAL["compare"]((ref, old_rows, old_files, old_job), new)
    game = json.loads(files["practice.json"])
    lives = game["maze_attempts"]
    peaks = [POINTS["checked_point"](files, life["peak"], rows) for life in lives if life["peak"]]
    assert peaks[0] == summary["first_life_peak"] and max(p["score"] for p in peaks) == summary["peak"]["score"]
    route = None
    if board == "july":
        first = lives[0]
        end = POINTS["checked_point"](files, first["depletion"], rows)["frame"] if first["depletion"] else max(rows)
        crossing = PREVIOUS["first_life_crossing"](game, rows, end, 50)
        route = dict(crossing=crossing, pictured_first_life_peak=peaks[0], passed=crossing is not None)
        if crossing:
            frame = crossing["frame"]
            digest = rows[frame]["image_sha256"]
            name = f"junction/{digest}.jpg"
            if name in old_files and old_rows.get(frame, {}).get("image_sha256") == digest:
                point = dict(crossing, image=name, sha256=digest)
                assert POINTS["checked_point"](old_files, point, rows) == crossing
                route["crossing_picture"] = dict(archive="../../july.tar.xz", member=name, sha256=digest)
    passed = (summary["full_and_clean"] and summary["game_seconds"] == 600
              and summary["peak"]["score"] >= threshold and (route is None or route["passed"]))
    return dict(date=day, host=job["host"], notebook=job["notebook"], previous_notebook=ids["parent"],
                seed=summary["seed"], opening_walls_sha256=summary["opening_walls_sha256"],
                game_seconds=summary["game_seconds"], delivered=summary["turn_count"], controls=summary["controls"],
                full_and_clean=summary["full_and_clean"], registered_peak=threshold,
                pictured_peak=summary["peak"], pictured_life_peaks=peaks, first_life_floor_50=route,
                comparison=comparison, passed=passed)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("board", choices=BOARDS)
    parser.add_argument("--records", type=Path, default=HERE)
    print(json.dumps(check(**vars(parser.parse_args())), indent=2))
