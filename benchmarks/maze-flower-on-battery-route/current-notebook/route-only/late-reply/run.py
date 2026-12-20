"""Run the single registered timing diagnostic after the two Mac circuits."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from play import JULY, maze


def run(work, project, kit):
    identity = json.loads((HERE.parent / "identity.json").read_bytes())["candidate"]
    book = work / "candidate.ipynb"
    assert sha256(book.read_bytes()).hexdigest() == identity
    jobs = [
        json.loads((work / "games" / (name + ".job.json")).read_bytes())
        for name in (JULY + "-trial", "ordinary", "profiled")
    ]
    assert all(j["notebook"] == identity and j["host"] == "mac" for j in jobs)
    assert all(a["end_ns"] <= b["start_ns"] for a, b in zip(jobs, jobs[1:]))
    destination = work / "late-reply"
    destination.mkdir()
    start = time.monotonic_ns()
    assert start >= jobs[-1]["end_ns"]
    with (destination / "game.log").open("x") as log:
        proc = subprocess.run(
            [
                sys.executable,
                __file__,
                "game",
                project,
                kit,
                book,
                destination / "game",
            ],
            cwd=project,
            stdout=log,
            stderr=subprocess.STDOUT,
            env=dict(os.environ, LP_NUM_THREADS="1", POLARS_MAX_THREADS="1"),
        )
    receipt = dict(
        host="mac",
        date=JULY,
        notebook=identity,
        timed_frame=11960,
        start_ns=start,
        end_ns=time.monotonic_ns(),
        exit=proc.returncode,
    )
    (destination / "job.json").write_text(json.dumps(receipt, indent=2) + "\n")
    return proc.returncode


if __name__ == "__main__":
    if sys.argv[1:2] == ["game"]:
        maze(*(Path(v).resolve() for v in sys.argv[2:]), JULY, timed_frame=11960)
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("work", type=Path)
        parser.add_argument("project", type=Path)
        parser.add_argument("kit", type=Path)
        args = parser.parse_args()
        raise SystemExit(
            run(args.work.resolve(), args.project.resolve(), args.kit.resolve())
        )
