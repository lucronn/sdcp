"""Replay every recorded external puzzle observation through both full contestants."""

import json
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
PUZZLE = HERE.parent / "pictured-toggle-puzzle"
PARENT = PUZZLE / "split-grid-lines"


def replay(parent_project, candidate_project, official):
    result = {}
    protocol = json.loads((PARENT / "protocol.json").read_bytes())
    for tag in protocol["order"]:
        with TemporaryDirectory() as tmp:
            with tarfile.open(PARENT / tag / "take1.tar.gz") as tape:
                tape.extractall(tmp, filter="data")
            copies = {}
            for role, project, identity in (
                ("parent", parent_project, PARENT),
                ("trial", candidate_project, HERE),
            ):
                cmd = [
                    sys.executable,
                    str(PUZZLE / "replay_participant.py"),
                    str(project),
                    str(official),
                    str(Path(tmp) / "take1"),
                    str(identity / "identity.json"),
                    "candidate",
                ]
                copies[role] = json.loads(subprocess.check_output(cmd))
            for field in (
                "decision_count",
                "opening",
                "click_requests",
                "module_sha256",
            ):
                assert copies["parent"][field] == copies["trial"][field]
            result[tag] = {
                "checked_decisions": copies["trial"]["decision_count"],
                "clicks": copies["trial"]["click_requests"],
            }
    return result


if __name__ == "__main__":
    print(json.dumps(replay(*map(Path, sys.argv[1:])), indent=2))
