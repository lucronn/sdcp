"""Replay the actual notebook and the alternate opening, and read the upstream move counter."""

import json
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def identities(original, role):
    if role == "candidate":
        return original
    return {
        **original,
        "candidate": original["parent"],
        "parent": original["candidate"],
        "module": original["previous_module"],
        "previous_module": original["module"],
    }


def replay(folder, trial, parent, kit, vision):
    job = json.loads((folder / "job.json").read_bytes())
    original = json.loads((HERE / "identity.json").read_bytes())
    ids = identities(original, job["role"])
    assert ids["candidate"] == job["notebook"]
    sys.path.insert(0, str(HERE.parent))
    from read_status import read_status

    with TemporaryDirectory() as directory:
        temp = Path(directory)
        with tarfile.open(folder / "take1.tar.gz") as tape:
            tape.extractall(temp, filter="data")
        if job["exit"]:
            # Include the saved request that failed before it could be added to
            # the completed-turn log. Only this temporary replay copy changes.
            turns = temp / "take1/turns.jsonl"
            last = json.loads((temp / "take1/last-request.json").read_bytes())
            rows = turns.read_bytes().splitlines()
            if not rows or json.loads(rows[-1])["frame"] < last["frame"]:
                with turns.open("a") as stream:
                    stream.write(json.dumps(last) + "\n")
        identity = temp / "identity.json"
        identity.write_text(json.dumps(ids))
        full, opening = (
            (trial, parent) if job["role"] == "candidate" else (parent, trial)
        )
        for tag, source in (("candidate", full), ("parent", opening)):
            result = subprocess.run(
                [
                    sys.executable,
                    str(HERE.parent / "replay_participant.py"),
                    str(source),
                    str(kit),
                    str(temp / "take1"),
                    str(identity),
                    tag,
                ],
                check=False,
                capture_output=True,
            )
            if result.returncode:
                raise RuntimeError(result.stderr.decode())
            (folder / (tag + "-replay.json")).write_bytes(result.stdout)
    if job["exit"]:
        return
    readings = {
        when: read_status(folder / ("status-" + when + ".png"), vision)
        for when in ("before", "after")
    }
    (folder / "status-reads.json").write_text(json.dumps(readings, indent=2) + "\n")
    print(folder.name, readings["after"]["moves"], readings["after"]["completed"])


if __name__ == "__main__":
    replay(*(Path(a).resolve() for a in sys.argv[1:]))
