"""Keep the completed Linux timing journals with their organizer frame identities."""
from hashlib import sha256
import gzip
import json
from pathlib import Path
import platform
import sys


def records(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def pack(run, output):
    trace = run.with_name(run.name + "-trace")
    receipt = json.loads((run / "practice.json").read_bytes())
    listener = json.loads((run / "notebook/listening.json").read_bytes())
    clocks = {side: json.loads((trace / (side + "-clock.json")).read_bytes()) for side in ("gateway", "notebook")}
    assert clocks["notebook"]["pid"] == listener["pid"]
    assert clocks["gateway"]["host"] == clocks["notebook"]["host"]
    for clock in clocks.values():
        clock["host"] = sha256(clock["host"].encode()).hexdigest()
    sessions = {
        "clock": clocks, "kernel": platform.release(), "notebook_sha256": listener["notebook_sha256"],
        "gateway": records(trace/"gateway.jsonl"), "notebook": records(trace/"notebook.jsonl"),
        "agent": {ep["game"]: records(run/ep["evidence_directory"]/"decision-timings.jsonl") for ep in receipt["episodes"]},
    }
    with output.open("wb") as stream:
        stream.write(gzip.compress(json.dumps(sessions, separators=(",", ":")).encode(), mtime=0))


if __name__ == "__main__":
    pack(*(Path(arg) for arg in sys.argv[1:]))
