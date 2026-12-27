"""Check the original organizer requests, returned controls and game pictures."""
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]


def read(path):
    return json.loads(path.read_bytes())


def check(folder, expected, serialize, day="2032-01-14", salt="cave-vote-january14-v1", seconds=45):
    camera = run_path(str(BENCH / "unfamiliar-paddle/camera_replay.py"))
    frames = camera["verified_pictures"](folder, 20, serialize)
    receipt = read(folder / "practice.json")
    turns = [json.loads(line) for line in (folder / "turns.jsonl").read_text().splitlines()]
    assert receipt["notebook_sha256"] == expected
    assert (receipt["game"], receipt["practice_date"], receipt["practice_seed_salt"]) == (
        "cavebots", day, salt)
    assert receipt["game_s"] == seconds and not any(receipt[k] for k in ("dropped", "refused", "agent_errors"))
    expected_moves = (seconds * 20 - 1) // 4
    assert list(frames) == list(range(1, expected_moves*4+1)) and len(turns) == receipt["steps"] == expected_moves
    received = []
    for old, new in zip(turns, turns[1:]):
        ack = new["previous"]
        assert ack["ok"] and not ack["error"] and ack["tool"] == old["tool"]
        received.append([ack["tool"], ack["received_frame"], ack["run_frame"]])
    moves = [(turn["frame"], turn["tool"], turn["params"]) for turn in turns]
    photos = [v["jpeg"] for v in frames.values()]
    battle = receipt["cave_survival"]["best_battle_hud_interval"]
    for edge in ("start", "end"):
        assert frames[battle[edge+"_frame"]]["jpeg"] == battle["images"][edge]["sha256"]
    import polars as pl
    score, = pl.read_parquet(folder / "submission.parquet").to_dicts()
    assert score == receipt["gateway_row"]
    summary = {"notebook": expected, "seed": receipt["seed"], "frames": len(photos), "moves": len(moves),
               "confirmed_previous_actions": len(received), "battle_seconds": battle["duration_s"],
               "digs": receipt["cave_digs"], "paid_buildings": len(receipt["cave_builds"]["verified"]),
               "official_score": score["score"], "raw_score": receipt["raw_score"],
               "ordered_jpegs_sha256": sha256("".join(photos).encode()).hexdigest()}
    return summary, photos, moves, received


def compare(root, kit, trial_study=HERE, *, day="2032-01-14", salt="cave-vote-january14-v1", seconds=45):
    sys.path.insert(0, str(kit))
    from kaggle_evaluation.core.relay import Client
    from build import PARENT
    serialize = Client("127.0.0.1").serialize_request
    a, b = (check(root / ("live-" + role), read(pins / "package.json")["notebook"], serialize, day, salt, seconds)
            for role, pins in (("parent", PARENT), ("trial", trial_study)))
    assert a[0]["seed"] == b[0]["seed"]
    matched = [sum(x == y for x, y in zip(left, right, strict=True)) for left, right in zip(a[1:], b[1:])]
    return {"selected": a[0], "trial": b[0], "matching_pictures": matched[0],
            "matching_moves": matched[1], "same_frame_receipts": matched[2],
            "same_pictured_outcome": a[0]["battle_seconds"] == b[0]["battle_seconds"]
                and a[0]["digs"] == b[0]["digs"] and a[0]["paid_buildings"] == b[0]["paid_buildings"]}


if __name__ == "__main__":
    print(json.dumps(compare(*map(Path, sys.argv[1:])), indent=2))
