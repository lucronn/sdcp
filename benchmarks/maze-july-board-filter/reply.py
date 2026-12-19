"""Compare a repeated-picture right arrow with a separate eleven-interval maze trace."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
import tarfile

import polars as pl

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "decision-timing/rpc-boundaries"))
from join_trace import join


def compare():
    ids = json.loads((HERE / "identity.json").read_bytes())
    with tarfile.open(HERE / "circuits/linux-clocks.tar.gz") as tape:
        def rows(name):
            return [json.loads(line) for line in tape.extractfile("blarglike/" + name).read().splitlines()]
        original = rows("turns.jsonl")
        clocks = rows("decision-timings.jsonl")
    index = next(i for i, row in enumerate(original) if row["frame"] == 212)
    prior, turn, after = original[index-1:index+2]
    def same_observation(row):
        return row["image_sha256"], row["tool"], row["params"]
    assert same_observation(prior) == same_observation(turn)
    assert sha256((HERE / "linux-turn-212.jpg").read_bytes()).hexdigest() == turn["image_sha256"]
    assert (prior["frame"], turn["tool"], turn["params"]) == (208, "press_key", {"key": "ArrowRight"})
    assert after["frame"] == 232 and after["previous"]["ok"]
    clock = clocks[index]
    assert clock["frame"] == turn["frame"] and clock["following_gap"]["count"] == 4
    original_parts = {k: round(clock["intervals"][k + "_ns"] / 1e6, 3)
                      for k in ("prepare", "ready_to_agent", "agent", "agent_to_return")}
    assert round(clock["intervals"]["elapsed_ns"] / 1e6, 3) == turn["relay_ms"]

    raw = json.loads(gzip.decompress((HERE / "diagnostic/linux-rpc.json.gz").read_bytes()))
    again = join(raw)
    receipt = json.loads((HERE / "diagnostic/practice.json").read_bytes())
    [game] = json.loads((HERE / "diagnostic/gga_run_details.json").read_bytes())["per_game_results"]
    assert (receipt["notebook_sha256"], receipt["source_sha256"]) == (ids["candidate"], ids["candidate_agent"])
    assert raw["receipt"]["notebook_sha256"] == ids["candidate"]
    assert receipt["practice_date"] == "2026-07-23" and receipt["practice_request_builder"] == "reuse-tool-catalog"
    assert receipt["seed"] == game["seed"] and game["game_id"] == "blarglike" and game["status"] == "ok"
    assert receipt["steps"] == game["steps"] == again["decisions"]
    assert receipt["decision_grid"]["unobserved_points"] == len(again["missing"])
    assert pl.read_parquet(HERE / "diagnostic/submission.parquet").to_dicts() == [receipt["gateway_row"]]
    turns = raw["turns"]
    by_frame = {turn["frame"]:turn for turn in turns}
    def measured(row):
        return dict(row, round_trip_ms=by_frame[row["frame"]]["relay_ms"])
    matches = []
    for i, (previous, current) in enumerate(zip(turns, turns[1:]), start=1):
        if (same_observation(previous) == same_observation(prior)
                and same_observation(current) == same_observation(turn)
                and current["frame"] == previous["frame"] + 4):
            matches.append(measured(again["rows"][i]))
    return dict(original=dict(frame=turn["frame"], previous_frame=prior["frame"],
                              picture=turn["image_sha256"], action=[turn["tool"], turn["params"]],
                              round_trip_ms=turn["relay_ms"], intervals_ms=original_parts,
                              missing=list(range(turn["frame"]+4, after["frame"], 4)), next_receipt=after["previous"]),
                repeat_decisions=again["decisions"], repeat_missing=again["missing"],
                same_two_pictures_and_controls=matches,
                repeat_slowest=measured(max(again["rows"], key=lambda r:r["total_ms"])))


if __name__ == "__main__":
    print(json.dumps(compare(), indent=2))
