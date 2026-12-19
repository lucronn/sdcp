"""Join the raw gateway and participant clocks, organizer receipts, and the replayed first click."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import tarfile

import polars as pl

from history import GAME, HERE, opening

PARTS = ("prepare_ns", "ready_to_agent_ns", "agent_ns", "agent_to_return_ns")


def measure(path, order, *, participant=None, host="linux", include_opening=True):
    with tarfile.open(path) as records:
        def read(name):
            return records.extractfile(name).read()

        def rows(name):
            return [json.loads(line) for line in read(name).splitlines()]

        official = json.loads(read("gga_run_details.json"))["per_game_results"]
        names = [r["game_id"] for r in official]
        expected = [GAME] if order == "alone" else ["off_line", "blarglike", "cavebots", GAME]
        assert names == expected
        parquet = pl.read_parquet(BytesIO(read("submission.parquet"))).to_dicts()
        assert [row["game_id"] for row in parquet] == names
        events = iter(rows("agent-timings.jsonl"))
        result = {"order": names, "games": {}}
        if participant is None:
            identity = json.loads((HERE.parent / "maze-startup-strip/identity.json").read_bytes())
            participant = (identity["candidate"], identity["candidate_agent"])
        assert host in ("linux", "mac")
        for game, info, parquet_row in zip(names, official, parquet, strict=True):
            turns = rows(game + "/turns.jsonl")
            clocks = rows(game + "/decision-timings.jsonl")
            receipt = json.loads(read(game + "/practice.json"))
            assert (receipt["notebook_sha256"], receipt["source_sha256"]) == participant
            assert receipt["game"] == game and receipt["game_s"] == info["elapsed_s"] == 30
            assert info["status"] == "ok" and receipt["practice_date"] == "2026-07-23"
            assert info["seed"] == receipt["seed"] and parquet_row == receipt["gateway_row"]
            assert len(turns) == len(clocks) == info["steps"] == receipt["steps"] == info["cadence_stats"]["replies"]
            frames = [r["frame"] for r in turns]
            grid = range(4, 600, 4)
            assert frames == sorted(set(frames)) and set(frames) <= set(grid)
            gaps = sorted(set(grid).difference(frames))
            assert len(gaps) == receipt["decision_grid"]["unobserved_points"]
            clocks_with_gap = []
            for i, (turn, clock) in enumerate(zip(turns, clocks, strict=True)):
                event = next(events)
                assert clock["ok"] == event["ok"] and clock["ok"]
                assert event["seconds"] == clock["seconds"] == turn["seconds"] == turn["frame"] / 20
                assert clock["frame"] == event["frame"] == turn["frame"] and clock["relay_ms"] == turn["relay_ms"]
                agent_time, gateway = event["agent_clock"], turn["gateway_clock"]
                assert agent_time == clock["agent_clock"] and agent_time["session"] == gateway["session"]
                times = (gateway["request_start_ns"], gateway["request_ready_ns"], agent_time["start_ns"],
                         agent_time["end_ns"], gateway["reply_ns"])
                expected_parts = [b-a for a, b in zip(times, times[1:])]
                interval = clock["intervals"]
                assert all(t >= 0 for t in expected_parts)
                assert expected_parts == [interval[k] for k in PARTS]
                assert sum(expected_parts) == interval["elapsed_ns"]
                assert round(sum(expected_parts) / 1e6, 3) == turn["relay_ms"]
                assert event["agent_wall_ns"] == clock["agent_wall_ns"] == expected_parts[2]
                assert event["agent_thread_cpu_ns"] == clock["agent_thread_cpu_ns"]
                if i+1 < len(turns) and frames[i+1] > frames[i]+4:
                    gap = clock["following_gap"]
                    assert gap["receipt"] == turns[i+1]["previous"]
                    assert gap["accounting"] in receipt["decision_grid"]["gap_receipts"]
                    bounded = list(range(frames[i]+4, frames[i+1], 4))
                    assert (gap["first"], gap["last"], gap["count"]) == (bounded[0], bounded[-1], len(bounded))
                    clocks_with_gap.extend(bounded)
                else:
                    assert "following_gap" not in clock
            assert sorted(clocks_with_gap) == [i for i in gaps if frames[0] < i < frames[-1]]
            result["games"][game] = dict(delivered=len(turns), missing=gaps, errors=info["action_errors"],
                                          drops=info["dropped"], replaced=info["cadence_stats"]["replaced"],
                                          refused=info["cadence_stats"]["refused"])
            if game == GAME and include_opening:
                first = opening(turns, receipt, info)
                new_hash = sha256(read("opening.jpg")).hexdigest()
                assert new_hash == first["opening_sha256"]
                same_photo = new_hash == sha256((HERE / (host+"-opening.jpg")).read_bytes()).hexdigest()
                same_click = first["tool"] == "click" and first["params"] == {"x": 796, "y": 628}
                first_clock = clocks[0]
                result["opening"] = dict(**first, same_picture=same_photo, same_click=same_click,
                                         intervals_ms={k.removesuffix("_ns"): round(first_clock["intervals"][k]/1e6, 3) for k in PARTS},
                                         agent_thread_cpu_ms=round(first_clock["agent_thread_cpu_ns"]/1e6, 3),
                                         timely_repeat=same_photo and same_click and first["next_frame"] == 8 and first["relay_ms"] <= 150)
        assert next(events, None) is None
        return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("order", choices=("alone", "fourth"))
    args = parser.parse_args()
    print(json.dumps(measure(args.archive, args.order), indent=2))
