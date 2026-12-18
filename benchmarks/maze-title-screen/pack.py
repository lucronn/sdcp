"""Keep ordinary game receipts and the per-turn evidence used for the dated comparison."""

import gzip
import json
import sys
from hashlib import sha256
from pathlib import Path


def lines(path):
    return list(map(json.loads, path.read_text().splitlines()))


def pack(run, destination):
    practice = json.loads((run / "practice.json").read_bytes())
    source = lines(run / "turns.jsonl")
    times = lines(run / "decision-timings.jsonl")
    assert [r["frame"] for r in source] == [r["frame"] for r in times]
    turns = []
    for row, clock in zip(source, times):
        assert (
            row["seconds"] == clock["seconds"]
            and clock["ok"]
            and row["relay_ms"] == clock["relay_ms"]
        )
        record = {
            k: row[k]
            for k in (
                "frame",
                "seconds",
                "tool",
                "params",
                "image_sha256",
                "previous",
                "grid_frames",
            )
        }
        record.update(
            hud=row.get("hud"),
            relay_ms=clock["relay_ms"],
            agent_cpu_ns=clock["agent_thread_cpu_ns"],
            agent_wall_ns=clock["agent_wall_ns"],
        )
        turns.append(record)
    hashes = {
        p: sha256((run / p).read_bytes()).hexdigest()
        for p in (
            "practice.json",
            "gga_run_details.json",
            "turns.jsonl",
            "decision-timings.jsonl",
            "submission.parquet",
        )
    }
    packed = {
        "practice": practice,
        "details": json.loads((run / "gga_run_details.json").read_bytes()),
        "sources": hashes,
        "turns": turns,
    }
    dest = destination / (run.name + ".json.gz")
    destination.mkdir(exist_ok=True, parents=True)
    dest.write_bytes(
        gzip.compress(json.dumps(packed, separators=(",", ":")).encode(), mtime=0)
    )
    print(run.name, len(turns), round(turns[0]["agent_cpu_ns"] / 1e6, 2))


if __name__ == "__main__":
    dest, *runs = map(Path, sys.argv[1:])
    for folder in runs:
        pack(folder, dest)
