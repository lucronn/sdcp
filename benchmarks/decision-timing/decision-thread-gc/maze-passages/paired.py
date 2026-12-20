"""Keep every paired CPU observation and both independent allocation measurements."""

import json
import platform
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

here = Path(__file__).resolve().parent


def execute(host, parent, candidate, sdk, games, capture, ledger, output):
    ids = json.loads((here / "identity.json").read_bytes())
    queries = here / "queries.json"
    raw = {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "host": host,
        "pairs": [],
        "memory": {},
        "verify": {},
    }

    raw["harness_sha256"] = {
        name: sha256((here / name).read_bytes()).hexdigest()
        for name in ("replay.py", "paired.py", "queries.json")
    }

    def worker(mode, role):
        cmd = [
            sys.executable,
            str(here / "replay.py"),
            mode,
            parent if role == "parent" else candidate,
            sdk,
            games,
            capture,
            ledger,
            str(queries),
        ]
        value = json.loads(subprocess.check_output(cmd))
        assert value["source"] == ids["parent_agent" if role == "parent" else "agent"]
        return value

    for pair in range(7):
        roles = ["parent", "candidate"] if pair % 2 == 0 else ["candidate", "parent"]
        values = {}
        for role in roles:
            values[role] = {mode: worker(mode, role) for mode in ("isolated", "whole")}
        raw["pairs"].append(dict(order=roles, measurements=values))
    for role in ("parent", "candidate"):
        for mode in ("memory", "verify"):
            raw[mode][role] = worker(mode, role)
    with Path(output).open("x") as stream:
        json.dump(raw, stream, indent=1)
        stream.write("\n")


if __name__ == "__main__":
    execute(*sys.argv[1:])
