"""Re-export every binary timing record from the one-minute Linux Cavebots control."""

from io import BytesIO, StringIO
import json
from pathlib import Path
import sys
import tarfile

import polars as pl

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "source"))
from practice_clock_file import MappedTimingReader
from practice_gc_report import indexed, interval_totals, key, ms


def verify(path):
    with tarfile.open(path) as archive:

        def raw(name):
            return archive.extractfile(name).read()

        practice = json.loads(raw("practice.json"))
        (gateway,) = json.loads(raw("gga_run_details.json"))["per_game_results"]
        (submission,) = pl.read_parquet(BytesIO(raw("submission.parquet"))).to_dicts()
        assert (
            practice["game"]
            == gateway["game_id"]
            == submission["game_id"]
            == "cavebots"
        )
        assert (
            gateway["seed"] == practice["seed"]
            and practice["practice_date"] == "2026-07-23"
        )
        notebook = json.loads(raw("notebook/listening.json"))
        assert notebook["notebook_sha256"] == practice["notebook_sha256"]
        assert (
            practice["notebook_sha256"]
            == json.loads((HERE / "results.json").read_bytes())["linux"]["notebook"]
        )
        assert (
            0 < practice["game_s"] == gateway["render_stats"]["game_s"] <= 60
            and practice["minutes"] == 1
        )
        clocks = list(map(json.loads, raw("decision-timings.jsonl").splitlines()))
        turns = list(map(json.loads, raw("turns.jsonl").splitlines()))
        events = indexed(
            list(map(json.loads, raw("notebook/decision-gc.jsonl").splitlines()))
        )
        export = StringIO()
        reader = MappedTimingReader(
            BytesIO(raw("notebook/agent-timings.bin")),
            export,
            notebook["profile_clock"]["session"],
        )
        frames, total_wall, total_cpu, pauses = [], 0, 0, 0
        for timer, turn in zip(clocks, turns, strict=True):
            measured = json.loads(reader.readline())
            assert all(measured[k] == timer[k] for k in measured)
            assert (
                turn["frame"] == timer["frame"]
                and turn["seconds"] == timer["seconds"]
                and timer["ok"]
            )
            outer, agent = turn["gateway_clock"], timer["agent_clock"]
            assert outer["session"] == agent["session"]
            assert (
                outer["request_start_ns"]
                <= outer["request_ready_ns"]
                <= agent["start_ns"]
                <= agent["end_ns"]
                <= outer["reply_ns"]
            )
            row = events.pop(key(agent))
            wall, cpu = interval_totals(row, timer)
            total_wall += wall
            total_cpu += cpu
            pauses += len(row["intervals"])
            frames.append(turn["frame"])
        assert reader.readline() == "" and not events
        assert export.getvalue().encode() == raw("notebook/agent-timings.jsonl")
        assert (
            len(frames)
            == gateway["cadence_stats"]["replies"]
            == practice["steps"]
            == gateway["steps"]
        )
        assert frames == sorted(set(frames)) and set(frames) <= set(range(4, 1200, 4))
        missing = sorted(set(range(4, 1200, 4)) - set(frames))
        if practice["game_s"] == 60:
            assert practice["decision_grid"]["unobserved_points"] == len(missing)
        return {
            "notebook": practice["notebook_sha256"],
            "delivered": len(frames),
            "scheduled": 299,
            "game_seconds": practice["game_s"],
            "met_full_schedule": len(frames) == 299 and practice["game_s"] == 60,
            "missing": missing,
            "status": gateway["status"],
            "action_errors": gateway["action_errors"],
            "dropped": gateway["dropped"],
            "refused": gateway["cadence_stats"]["refused"],
            "replaced": gateway["cadence_stats"]["replaced"],
            "mapped_clocks_match_json_export": True,
            "collection_events": pauses,
            "total_collection_ms": ms(total_wall),
            "total_collection_cpu_ms": ms(total_cpu),
        }


if __name__ == "__main__":
    print(json.dumps(verify(HERE / "mapped-cavebots.tar.gz"), indent=2))
