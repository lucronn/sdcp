"""Retain raw organizer outputs, independent and ordinary clocks, and pictured opening checksums."""

import gzip
import hashlib
import json
import shutil
import sys
from pathlib import Path


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def lines(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def pack(run, project, destination, original_parent=None):
    name = run.name
    ready = read(run / "notebook/listening.json")
    practice = read(run / "practice.json")
    episodes = practice.get("episodes", [practice])
    ledger = {}
    pictures = destination / "pictures"
    pictures.mkdir(parents=True, exist_ok=True)
    for episode in episodes:
        evidence = run / episode["evidence_directory"]
        rows = lines(evidence / "turns.jsonl")
        timing = evidence / "decision-timings.jsonl"
        opening = {}
        for file in sorted((evidence / "opening").glob("*.jpg"))[:1]:
            frame = int(file.stem)
            picture = file.read_bytes()
            identity = digest(picture)
            assert identity == next(
                r["image_sha256"] for r in rows if r["frame"] == frame
            )
            path = pictures / (identity + ".jpg")
            if not path.exists():
                path.write_bytes(picture)
            assert path.read_bytes() == picture
            opening[str(frame)] = identity
        ledger[episode["game"]] = {"turns": rows, "opening": opening}
        if timing.exists():
            ledger[episode["game"]]["joined"] = lines(timing)
    raw = {
        "ready": ready,
        "served_agent": digest((run / "notebook/agent.py").read_bytes()),
        "runner": {
            key: digest((project / key).read_bytes())
            for key in ("practice_notebook.py", "practice_timing.py")
        },
        "practice": practice,
        "gateway": read(run / "gga_run_details.json"),
        "games": ledger,
    }
    if original_parent is not None:
        raw["original_parent"] = digest(original_parent.read_bytes())
    calls = run / "notebook/agent-timings.jsonl"
    if calls.exists():
        raw["agent"] = lines(calls)
    trace = run.with_name(name + "-trace")
    if trace.is_dir():
        clocks = {
            side: read(trace / (side + "-clock.json"))
            for side in ("gateway", "notebook")
        }
        assert clocks["notebook"]["pid"] == ready["pid"]
        assert clocks["notebook"]["host"] == clocks["gateway"]["host"]
        for clock in clocks.values():
            clock["host"] = digest(clock["host"].encode())
        raw["independent"] = {
            "clocks": clocks,
            "gateway": lines(trace / "gateway.jsonl"),
            "notebook": lines(trace / "notebook.jsonl"),
        }
    games = destination / "games"
    games.mkdir(exist_ok=True)
    (games / (name + ".json.gz")).write_bytes(
        gzip.compress((json.dumps(raw, separators=(",", ":")) + "\n").encode(), mtime=0)
    )
    shutil.copyfile(run / "submission.parquet", games / (name + ".parquet"))


if __name__ == "__main__":
    pack(*map(Path, sys.argv[1:]))
