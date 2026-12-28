"""Check eight-frame requests against every spawn using the published slide referee."""
from argparse import ArgumentParser
from hashlib import sha256
from itertools import pairwise
import json
from pathlib import Path
from runpy import run_path


REFEREE = "31da6ef92d782106aa4c2db2f0d1422ad55a246d7f50459787c5b975663d9980"
KEYS = {"h": "ArrowLeft", "j": "ArrowDown", "k": "ArrowUp", "l": "ArrowRight"}
TAIL = {"end before receipt", "end before settled picture"}


def successors(slide, previous):
    board = previous["before"]
    moved, gain = slide(board, KEYS[previous["key"]])
    if len(board) != 16 or moved == board or gain != previous["gain"]:
        raise ValueError(f"Invalid verified slide at frame {previous['frame']}")
    boards = []
    for cell, tile in enumerate(moved):
        if tile == 0:
            for value in (2, 4):
                boards.append(moved[:cell] + [value] + moved[cell + 1:])
    if previous["after"] not in boards:
        raise ValueError(f"Invalid observed spawn at frame {previous['frame']}")
    return boards


def audit(path, slide):
    raw = path.read_bytes()
    result = json.loads(raw)
    attempts = result["attempts"]
    measured = result["original_measure"]
    if len(attempts) != result["summary"]["attempts"] or len(attempts) != measured["actions"]["press_key"]:
        raise ValueError("Request count disagrees with recorded actions")
    tail = []
    for request in attempts:
        if request["outcome"] == "unknown" and request.get("reason") in TAIL:
            tail.append({"frame": request["frame"], "reason": request["reason"]})
        elif request["outcome"] != "verified" or tail:
            raise ValueError(f"Unresolved transition before the tail at frame {request['frame']}")

    early = streak = longest = checked = spawn_checks = matched = 0
    crowded = crowded_verified = crowded_points = 0
    blocked = []
    for previous, request in pairwise(attempts):
        frame = request["frame"]
        interval = frame - previous["frame"]
        if interval <= 0:
            raise ValueError("Requests must be strictly chronological")
        if interval != 8:
            streak = 0
            continue
        early += 1
        streak += 1
        longest = max(longest, streak)
        if previous["outcome"] != "verified":
            continue
        if request.get("before") is not None:
            if request["before"] != previous["after"]:
                raise ValueError(f"Discontinuous board at frame {frame}")
            matched += 1
        elif request["outcome"] == "verified":
            raise ValueError(f"Missing verified pre-board at frame {frame}")
        checked += 1
        possibilities = successors(slide, previous)
        # Two possible ranks per vacancy. Count the reply's observed gain.
        if len(possibilities) <= 12:
            crowded += 1
            if request["outcome"] == "verified":
                crowded_verified += 1
                crowded_points += request["gain"]
        for board in possibilities:
            spawn_checks += 1
            moved, _ = slide(board, KEYS[request["key"]])
            if moved == board:
                blocked.append({"frame": frame, "key": request["key"], "board": board})

    return {
        "result_sha256": sha256(raw).hexdigest(), "notebook": measured["notebook"], "seed": measured["seed"],
        "requests": len(attempts), "eight_frame_intervals": early, "longest_consecutive_intervals": longest,
        "checked_early_requests": checked, "spawn_checks": spawn_checks, "blocked_spawns": blocked,
        "matched_early_pre_boards": matched, "missing_early_pre_boards": early - matched,
        "crowded_requests": crowded, "crowded_verified": crowded_verified, "crowded_points": crowded_points,
        "early_without_verified_prior": early - checked, "unconfirmed_tail_count": len(tail), "tail": tail,
    }


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("benchmarks", type=Path, metavar="BENCHMARKS")
    parser.add_argument("results", type=Path, nargs="+", metavar="RESULT_JSON")
    args = parser.parse_args()
    referee = args.benchmarks / "animated-number-merge/check.py"
    if sha256(referee.read_bytes()).hexdigest() != REFEREE:
        raise ValueError("Changed slide referee")
    slide = run_path(str(referee))["slide"]
    runs = [audit(path, slide) for path in args.results]
    print(json.dumps({"referee_sha256": REFEREE, "runs": runs}, indent=2))
    if any(run["blocked_spawns"] for run in runs):
        raise SystemExit(1)
