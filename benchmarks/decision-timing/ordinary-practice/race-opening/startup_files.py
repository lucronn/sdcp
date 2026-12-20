"""Read startup landmarks left by each ordinary fresh notebook process."""

import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path


def creation_ns(path):
    stamp = path.stat()
    if hasattr(stamp, "st_birthtime_ns"):
        return stamp.st_birthtime_ns
    if hasattr(stamp, "st_birthtime"):
        return round(stamp.st_birthtime * 1e9)
    birth = subprocess.check_output(["stat", "--format=%w", path], text=True).strip()
    if birth == "-":
        raise ValueError(f"Filesystem creation time unavailable for {path.name}")
    return int(subprocess.check_output(["date", "--date", birth, "+%s%N"], text=True))


def landmarks(work):
    result = {}
    for job in sorted((work / "measurements").glob("[0-9]*.json")):
        data = json.loads(job.read_bytes())
        directory = job.parent / job.stem / "notebook"
        files = [
            directory / "agent.py",
            *sorted(directory.glob("*_v1.so")),
            directory / "listening.json",
        ]
        result[job.stem] = {
            path.name: {
                "mtime_unix_ns": path.stat().st_mtime_ns,
                "sha256": sha256(path.read_bytes()).hexdigest(),
            }
            for path in files
        }
        result[job.stem]["server.log"] = {
            "birth_unix_ns": creation_ns(directory / "server.log")
        }
        assert (
            result[job.stem]["listening.json"]["mtime_unix_ns"]
            == data["ready_file_unix_ns"]
        )
    assert set(result) == {"01-parent", "01-trial", "02-trial", "02-parent"}
    return result


if __name__ == "__main__":
    print(json.dumps(landmarks(Path(sys.argv[1])), indent=2))
