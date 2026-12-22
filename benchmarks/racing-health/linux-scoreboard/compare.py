"""Compare the recorded and current practice readers with independent score transcriptions."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

import polars as pl


def read(path):
    return json.loads(path.read_bytes())


def compare(race, labels):
    from agent import track_image
    from race_score import read_race_score, summarize_races

    packets = read(race / "pictures.json")
    turns = [json.loads(line) for line in (race / "turns.jsonl").read_bytes().splitlines()]
    practice = read(race / "practice.json")
    official, = read(race / "gga_run_details.json")["per_game_results"]
    parquet, = pl.read_parquet(race / "submission.parquet").to_dicts()
    expected = read(labels)
    assert parquet == practice["gateway_row"] and parquet["game_id"] == official["game_id"] == "off_line"
    assert practice["raw_score"] == official["score"] and expected["seed"] == practice["seed"] == official["seed"]
    assert len(packets) == len(turns) == len(expected["scores"]) == official["steps"]
    assert practice["steps"] == official["cadence_stats"]["replies"] == len(turns)
    assert official["status"] == "ok" and not any((
        official["action_errors"], official["dropped"], official["cadence_stats"]["refused"],
        official["render_stats"]["input_timeouts"], practice["agent_errors"], practice["refused"], practice["dropped"],
    ))
    assert all(t["previous"].get("ok") and not t["previous"].get("dropped") for t in turns[1:])
    assert [t["frame"] for t in turns] == list(range(4, official["picture_stats"]["drawn"], 4))
    assert official["picture_stats"]["drawn"] == round(20 * expected["seconds"]) == round(20 * official["elapsed_s"])
    all_images = {key for packet in packets for _, key in packet["recent"]}
    for key in all_images:
        assert sha256((race / "pictures" / (key + ".jpg")).read_bytes()).hexdigest() == key
    comparisons = {"previous": Counter(), "current": Counter()}
    readings = {name: [] for name in comparisons}
    lost = []
    wrong = {name: [] for name in comparisons}
    first_recovered = None
    for pkt, turn, truth in zip(packets, turns, expected["scores"], strict=True):
        frame, key = turn["frame"], pkt["image"]
        assert pkt["recent"][-1][1] == turn["image_sha256"] == key and pkt["frame"] == frame
        data = (race / "pictures" / (key + ".jpg")).read_bytes()
        board = track_image(data)
        current = read_race_score(board)
        previous = turn["race_screen"], turn["race_score"]
        screen = "menu" if frame in expected["menu_frames"] else "racing"
        for name, pair in (("previous", previous), ("current", current)):
            seen, number = pair
            assert seen == screen
            readings[name].append((frame, seen, number))
            if screen != "racing":
                assert pair == previous
                continue
            if truth is None:
                comparisons[name]["unlabeled"] += 1
            elif number is None:
                comparisons[name]["unknown"] += 1
            elif number == truth:
                comparisons[name]["correct"] += 1
            else:
                comparisons[name]["wrong"] += 1
                wrong[name].append([frame, number, truth])
        if screen == "racing" and truth is not None:
            if previous[1] == truth and current[1] != truth:
                lost.append(frame)
            if first_recovered is None and previous[1] != truth and current[1] == truth:
                first_recovered = dict(frame=frame, previous=previous[1], score=truth, jpeg=key)
    counts = {name: {k: c[k] for k in ("correct", "wrong", "unknown", "unlabeled")} for name, c in comparisons.items()}
    summaries = {name: summarize_races(samples) for name, samples in readings.items()}
    assert summaries["previous"] == practice["racing"]
    final = summaries["current"]
    last = turns[-1]
    n = counts["current"]
    coverage = n["correct"] / (n["correct"] + n["unknown"] + n["wrong"])
    final_matches = final["ongoing_through_frame"] == last["frame"] and final["ongoing_score"] == expected["scores"][-1]
    return dict(seed=practice["seed"], turns=len(turns), drawn=official["picture_stats"]["drawn"],
                distinct_camera_images=len(all_images), raw=official["score"], parquet=parquet,
                notebook=practice["notebook_sha256"], source_browser=practice["rendering"]["browser"],
                counts=counts, wrong=wrong, first_recovered=first_recovered, lost_correct_frames=lost,
                scores=summaries, final_matches=final_matches, exact_fraction=coverage,
                passes_linux_gate=coverage >= .95 and n["wrong"] == 0 and final_matches)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("race", type=Path)
    cli.add_argument("labels", type=Path)
    cli.add_argument("practice_source", type=Path)
    args = cli.parse_args()
    sys.path.insert(0, str(args.practice_source.resolve()))
    print(json.dumps(compare(args.race, args.labels), indent=2))
