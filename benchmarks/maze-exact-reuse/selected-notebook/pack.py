"""Verify a completed practice directory and preserve its decision journals."""

import gzip
import json
import sys
from hashlib import sha256
from pathlib import Path

import polars as pl


def read(path):
    return json.loads(path.read_bytes())


def lines(path):
    return list(map(json.loads, path.read_bytes().splitlines()))


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def pack(run, identity, output, mode):
    ids = read(identity)
    sources = ids["previous_sources" if mode == "parent" else "candidate_sources"]
    listener = run / "notebook"
    assert read(listener / "listening.json")["notebook_sha256"] == ids[mode]
    assert all(
        digest(listener / name) == sources[name]
        for name in ("agent.py", "jpeg_rows.py")
    )
    assert (listener / "jpeg_rows_v1.so").stat().st_size > 0
    report = read(run / "practice.json")
    episodes = report.get("episodes", [report])
    gateway = read(run / "gga_run_details.json")["per_game_results"]
    parquet = pl.read_parquet(run / "submission.parquet").to_dicts()
    assert len(episodes) == len(gateway) == len(parquet)
    all_calls = lines(listener / "agent-timings.jsonl")
    cursor = 0
    games = []
    for ep in episodes:
        folder = run / ep["evidence_directory"]
        assert (
            folder.resolve().is_relative_to(run.resolve())
            and read(folder / "practice.json") == ep
        )
        assert ep["gateway_row"] in parquet and ep["notebook_sha256"] == ids[mode]
        assert ep["source_sha256"] == sources["agent.py"]
        assert (
            ep["practice_date"] == "2026-03-11"
            and ep["practice_request_builder"] == "reuse-tool-catalog"
        )
        [official] = [r for r in gateway if r["game_id"] == ep["game"]]
        assert official["steps"] == ep["steps"]
        turns = lines(folder / "turns.jsonl")
        clocks = lines(folder / "decision-timings.jsonl")
        assert ep["decision_timing"]["paired_calls"] == len(turns) == ep["steps"]
        rows = []
        for step, clock in zip(turns, clocks, strict=True):
            call = all_calls[cursor]
            cursor += 1
            assert clock == dict(call, relay_ms=step["relay_ms"])
            assert (step["seconds"], step["frame"]) == (
                clock["seconds"],
                clock["frame"],
            )
            assert clock["ok"] == ("agent_error" not in step)
            if step["seconds"] <= 12:
                jpeg = folder / "opening" / f"{step['frame']:05d}.jpg"
                assert (
                    digest(jpeg) == step["image_sha256"]
                    and jpeg.stat().st_size == step["image_bytes"]
                )
            rows.append(
                dict(
                    step,
                    agent_cpu_ns=clock["agent_thread_cpu_ns"],
                    agent_wall_ns=clock["agent_wall_ns"],
                    ok=clock["ok"],
                )
            )
        peak = None
        if ep["game"] == "blarglike":
            best = read(folder / "best.json")
            assert best == ep["displayed_peak"]
            [pictured] = [row for row in rows if row["frame"] == best["frame"]]
            peak = digest(folder / "best.jpg")
            assert peak == pictured["image_sha256"]
        games.append(
            dict(
                receipt=ep,
                gateway_status=official["status"],
                turns=rows,
                peak_image=peak,
                sources={
                    name: digest(folder / name)
                    for name in (
                        "practice.json",
                        "turns.jsonl",
                        "decision-timings.jsonl",
                    )
                },
            )
        )
    assert cursor == len(all_calls)
    data = dict(
        notebook=ids[mode],
        agent=sources["agent.py"],
        jpeg_module=sources["jpeg_rows.py"],
        native_filter=digest(listener / "jpeg_rows_v1.so"),
        games=games,
        parquet=parquet,
        sources={
            name: digest(run / name)
            for name in (
                "practice.json",
                "submission.parquet",
                "gga_run_details.json",
                "notebook/agent-timings.jsonl",
            )
        },
    )
    output.write_bytes(
        gzip.compress(
            (json.dumps(data, separators=(",", ":")) + "\n").encode(), mtime=0
        )
    )


def run_order(root, host):
    result = {}
    for label in ("parent", "candidate", "circuit"):
        folder = root / f"{host}-{label}"
        ready, done = folder / "notebook/listening.json", folder / "practice.json"
        result[label] = dict(
            listener_ready_unix_ns=ready.stat().st_mtime_ns,
            receipt_written_unix_ns=done.stat().st_mtime_ns,
            practice_sha256=digest(done),
            notebook=read(ready)["notebook_sha256"],
        )
    return result


if __name__ == "__main__":
    if sys.argv[1] == "--order":
        print(json.dumps(run_order(Path(sys.argv[2]), sys.argv[3]), indent=2))
    else:
        pack(*map(Path, sys.argv[1:4]), sys.argv[4])
