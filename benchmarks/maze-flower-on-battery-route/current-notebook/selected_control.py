"""Play one matched Linux control after a registered candidate circuit falls short."""

from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time


def control(work, project, official, mode):
    assert mode in ("profiled", "ordinary")
    games = work / "games"
    last = json.loads((games / "ordinary.job.json").read_bytes())
    assert last["host"] == "linux" and (games / "ordinary/practice.json").is_file()
    out = work / "selected-control"
    out.mkdir()
    book = project / "runs/verified-notebooks/current.ipynb"
    identity = sha256(book.read_bytes()).hexdigest()
    assert identity == json.loads((work / "build.json").read_bytes())["parent"]
    cmd = [
        sys.executable,
        str(project / "practice_notebook.py"),
        str(book),
        str(out / mode),
        "--official",
        str(official),
        "--games",
        "all",
        "--minutes",
        "0.5",
        "--practice-date",
        "2026-07-23",
        "--hash-frames",
        "--reuse-tool-catalog",
    ]
    if mode == "profiled":
        cmd.append("--profile-decisions")
    start = time.monotonic_ns()
    assert last["end_ns"] <= start
    with (out / (mode + ".log")).open("x") as log:
        run = subprocess.run(
            cmd,
            cwd=project,
            stdout=log,
            stderr=subprocess.STDOUT,
            env=dict(os.environ, LP_NUM_THREADS="1", POLARS_MAX_THREADS="1"),
        )
    job = dict(
        slot=mode,
        role="parent",
        date="2026-07-23",
        notebook=identity,
        host="linux",
        start_ns=start,
        end_ns=time.monotonic_ns(),
        exit=run.returncode,
    )
    (out / (mode + ".job.json")).write_text(json.dumps(job, indent=2) + "\n")
    return run.returncode


if __name__ == "__main__":
    sys.exit(control(*(Path(arg).resolve() for arg in sys.argv[1:4]), sys.argv[4]))
