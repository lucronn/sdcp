"""Reconstruct the two Off Line results from the archived organizer and camera records."""

import argparse
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import sys

import polars as pl
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "paired-arrows"))
from motion import field_bounds

NOTEBOOKS = {
    "released": "1ec6574eb7e1e48557c018c7e99db51cbb8abe0a809dacb1022385b40740cc3c",
    "trial": "a145b6d6ccac385d912bd851bf8916b3b6673e6ecd5630bd33850941b4915d3c",
}


def read(path):
    return json.loads(path.read_bytes())


def inspect(root, role):
    from race_score import read_race_score, read_racing_line, summarize_races, summarize_racing_line

    folder = root / role
    practice = read(folder / "practice.json")
    official, = read(folder / "gga_run_details.json")["per_game_results"]
    submission, = pl.read_parquet(folder / "submission.parquet").to_dicts()
    assert practice["game"] == official["game_id"] == submission["game_id"] == "off_line"
    assert practice["practice_date"] == "2026-12-21" and practice["practice_seed_salt"] == "sdcp-longitudinal-a"
    assert practice["notebook_sha256"] == NOTEBOOKS[role]
    assert practice["gateway_row"] == submission and official["normalized_score"] == submission["score"]
    assert practice["raw_score"] == official["score"]
    packets = read(folder / "pictures.json")
    turns = [json.loads(line) for line in (folder / "turns.jsonl").read_bytes().splitlines()]
    assert [t["frame"] for t in turns] == [p["frame"] for p in packets] == list(range(4, 1200, 4))
    assert [t["seconds"] for t in turns] == [p["seconds"] for p in packets]
    assert all(t["previous"].get("ok") and not t["previous"].get("dropped") for t in turns[1:])
    assert len(turns) == official["steps"] == practice["steps"] == official["cadence_stats"]["replies"]
    assert official["status"] == "ok" and practice["game_s"] == official["elapsed_s"] == 60
    assert official["picture_stats"]["drawn"] == 1200
    assert not any((official["action_errors"], official["dropped"], official["cadence_stats"]["refused"],
                    official["render_stats"]["input_timeouts"], practice["agent_errors"], practice["dropped"],
                    practice["refused"]))
    pictures = folder / "pictures"
    keys = {key for packet in packets for _, key in packet["recent"]}
    for key in keys:
        assert sha256((pictures / (key + ".jpg")).read_bytes()).hexdigest() == key
    bounds = field_bounds(pictures / (packets[0]["image"] + ".jpg"))

    @lru_cache(maxsize=512)
    def observed(key):
        with Image.open(pictures / (key + ".jpg")) as image:
            board = image.convert("RGB").crop(bounds).resize((256, 256), Image.Resampling.BOX)
        screen, score = read_race_score(board)
        return screen, score, read_racing_line(board) if screen == "racing" else None

    readings = []
    unread_scores = []
    for turn, packet in zip(turns, packets, strict=True):
        key = packet["image"]
        assert packet["recent"][-1][1] == turn["image_sha256"] == key
        screen, points, color = observed(key)
        assert (screen, color) == (turn["race_screen"], turn["race_line"])
        if screen == "racing" and points is None:
            unread_scores.append(turn["frame"])
        else:
            assert points == turn["race_score"]
        readings.append((turn["frame"], screen, points))
    scores = summarize_races(readings)
    stripe = summarize_racing_line(turns)
    assert scores == practice["racing"] and stripe == practice["racing_line"]
    peak = practice["racing_peak_picture"]
    assert peak["score"] == scores["best_visible"]
    assert sha256((folder / peak["image"]).read_bytes()).hexdigest() == peak["sha256"]
    assert packets[peak["frame"] // 4 - 1]["image"] == peak["sha256"]
    assert observed(peak["sha256"])[:2] == ("racing", peak["score"])
    return dict(peak=peak, green=stripe["green"], purple=stripe["purple"], unread=stripe["unread_racing"],
                finishes=len(scores["completed_scores"]), turns=len(turns), drawn=official["picture_stats"]["drawn"],
                raw=official["score"], saved=submission["score"], seed=official["seed"],
                notebook=NOTEBOOKS[role], opening=packets[0]["image"],
                unread_score_frames=unread_scores), turns, packets


def compare(root):
    released, left, left_packets = inspect(root, "released")
    trial, right, right_packets = inspect(root, "trial")
    assert released["opening"] == trial["opening"] and released["seed"] == trial["seed"]
    first = None
    for a, b, pa, pb in zip(left, right, left_packets, right_packets, strict=True):
        assert pa["recent"] == pb["recent"] and pa["held"] == pb["held"]
        if (a["tool"], a["params"]) != (b["tool"], b["params"]):
            first = dict(frame=a["frame"], seconds=a["seconds"], picture=pa["image"],
                         released=[a["tool"], a["params"]], trial=[b["tool"], b["params"]])
            break
    advance = (trial["peak"]["score"] >= released["peak"]["score"] + 3
               and trial["purple"] < released["purple"] and trial["finishes"] <= released["finishes"])
    return dict(released=released, trial=trial, first_different_control=first, advance=advance)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("originals", type=Path)
    parser.add_argument("practice_source", type=Path, help="The published practice source containing race_score.py")
    parser.add_argument("--check", action="store_true", help="Compare to the published result")
    args = parser.parse_args()
    sys.path.insert(0, str(args.practice_source.resolve()))
    result = compare(args.originals)
    if args.check:
        assert result == read(HERE / "results.json")
    print(json.dumps(result, indent=2))
