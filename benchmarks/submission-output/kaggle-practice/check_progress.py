"""Reconcile the live receipt arrival times with two original 65-second practice runs."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import tarfile
from tempfile import TemporaryDirectory

from review import read, require, verify_progress
from submission_output import audit_file


def compare(folder):
    records = {}
    histories = {}
    for mode in ("reporting", "control"):
        case = folder / mode
        turns = [json.loads(line) for line in (case / "turns.jsonl").read_text().splitlines()]
        clock, = read(case / "gga_run_details.json")["per_game_results"]
        score, = audit_file(case / "submission.parquet")["rows"]
        practice = read(case / "practice.json")
        timing = read(case / "arrival.json")
        require(timing["exit"] == 0 and clock["status"] == "ok" and clock["game_id"] == score["game_id"] == "off_line",
                "Expected a completed Off Line rehearsal")
        require(clock["render_stats"]["game_s"] == 65 and clock["picture_stats"]["drawn"] == 1300
                and len(turns) == clock["steps"] == clock["cadence_stats"]["replies"] == 324,
                "Missing turns or pictures in the 65-second game")
        require(all(practice[k] == 0 for k in ("refused", "agent_errors", "dropped")), "Unclean practice")
        if mode == "reporting":
            receipts = verify_progress(case, turns, "off_line", 1)
            arrivals = timing["receipts"]
            require([a["entry"] for a in arrivals] == receipts and len(receipts) == 2, "Live and saved receipts differ")
            first, second = (a["wall_s"] for a in arrivals)
            finish = timing["ended_wall_s"]
            require(0 <= first < second < finish and finish - first >= 45, "Receipts arrived late")
        else:
            require(not timing["receipts"] and not (case / "progress.jsonl").exists(), "Unexpected control receipt")
        picture = practice["practice_score"]["picture"]
        require(sha256((case / picture["image"]).read_bytes()).hexdigest() == picture["sha256"]
                == next(r["image_sha256"] for r in turns if r["frame"] == picture["frame"]), "Unverified score picture")
        records[mode] = {"notebook": practice["notebook_sha256"], "agent": practice["source_sha256"],
                         "game_s": clock["render_stats"]["game_s"], "seed": clock["seed"], "drawn": clock["picture_stats"]["drawn"],
                         "applied": clock["cadence_stats"]["replies"], "pictured_points": practice["practice_score"]["value"],
                         "wall_s": timing["ended_wall_s"], "receipts": timing["receipts"]}
        histories[mode] = [(r["frame"], r["tool"], r["params"], r["image_sha256"]) for r in turns]
    require(histories["reporting"] == histories["control"], "Player decisions or delivered camera images differ")
    new, old = records["reporting"], records["control"]
    require(all(new[k] == old[k] for k in ("notebook", "agent", "seed", "pictured_points")), "Different entrants, roads or scores")
    return {"host": "macOS arm64", "game": "Off Line", "matched_turns": len(histories["control"]),
            "first_receipt_before_exit_s": round(new["wall_s"] - new["receipts"][0]["wall_s"], 3), "runs": records}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("originals", type=Path)
    parser.add_argument("--check", type=Path)
    args = parser.parse_args()
    with TemporaryDirectory() as tmp, tarfile.open(args.originals) as archive:
        archive.extractall(tmp, filter="data")
        report = compare(Path(tmp))
    if args.check:
        require(report == read(args.check), "Published live-receipt comparison differs")
    print(json.dumps(report, indent=2, allow_nan=False))
