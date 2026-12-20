"""Run the registered real maze comparisons and ordinary four-game trials."""

import argparse
import json
import os
import subprocess
import sys
import time
from hashlib import sha256
from pathlib import Path

JULY = "2026-07-23"
HOLDOUT = "2026-12-21"
JUNCTIONS = {
    7064,
    7068,
    7072,
    7076,
    7080,
    7084,
    7104,
    7384,
    7388,
    7392,
    7396,
    7400,
    7404,
}


def maze(project, kit, notebook, out, day, *, timed_frame=None):
    sys.path.insert(0, str(project))
    import practice_notebook as practice

    original_observer = practice.Observations
    retained = {}
    slowest = None

    class Pictures(original_observer):
        def record(self, log, packet, reply, elapsed_ms):
            nonlocal slowest
            super().record(log, packet, reply, elapsed_ms)
            if day == JULY and packet["frame"] in JUNCTIONS:
                (self.folder / f"junction-{packet['frame']}.jpg").write_bytes(
                    packet["image"]
                )
            if timed_frame is not None:
                frame = packet["frame"]
                if frame in (timed_frame - 4, timed_frame, timed_frame + 4):
                    retained[frame] = packet["image"]
                if slowest is None or elapsed_ms > slowest[0]:
                    slowest = elapsed_ms, frame, packet["image"]

    practice.Observations = Pictures
    opts = argparse.Namespace(
        notebook=notebook,
        output=out,
        official=kit,
        games="blarglike",
        minutes=10,
        practice_date=practice.practice_day(day),
        profile_decisions=timed_frame is not None,
        reuse_tool_catalog=True,
        hash_frames=True,
        cave_digs=False,
        maze_motion=True,
    )
    try:
        with practice.official_dataset(kit) as data:
            practice.practice(opts, data)
    finally:
        practice.Observations = original_observer
        if slowest is not None:
            retained[slowest[1]] = slowest[2]
        for frame, picture in retained.items():
            (out / f"timed-{frame}.jpg").write_bytes(picture)


def jobs(work, project, kit, host, recorded_control=None):
    identities = json.loads((work / "build.json").read_bytes())
    games = work / "games"
    games.mkdir(exist_ok=True)
    modes = ("ordinary", "profiled") if host == "mac" else ("profiled", "ordinary")
    schedule = (
        [(JULY + "-selected", "parent", JULY), (JULY + "-trial", "candidate", JULY)]
        if host == "mac"
        else []
    )
    schedule += [(name, "candidate", None) for name in modes]
    if recorded_control is not None:
        receipt = json.loads(recorded_control.read_bytes())
        assert host == receipt["host"] == "mac" and receipt["role"] == "parent"
        assert receipt["slot"] == JULY + "-selected" and receipt["exit"] == 0
        assert receipt["notebook"] == identities["parent"] and receipt["date"] == JULY
        schedule.remove((JULY + "-selected", "parent", JULY))
    if host == "holdout":
        schedule = [
            (HOLDOUT + "-selected", "parent", HOLDOUT),
            (HOLDOUT + "-trial", "candidate", HOLDOUT),
        ]
    for tag, role, day in schedule:
        book = work / ("parent.ipynb" if role == "parent" else "candidate.ipynb")
        assert sha256(book.read_bytes()).hexdigest() == identities[role]
        out = games / tag
        info = games / (tag + ".job.json")
        assert not out.exists() and not info.exists()
        if day:
            cmd = [
                sys.executable,
                __file__,
                "maze",
                str(project),
                str(kit),
                str(book),
                str(out),
                day,
            ]
        else:
            cmd = [
                sys.executable,
                str(project / "practice_notebook.py"),
                str(book),
                str(out),
                "--official",
                str(kit),
                "--games",
                "all",
                "--minutes",
                "0.5",
                "--practice-date",
                JULY,
                "--hash-frames",
                "--reuse-tool-catalog",
            ]
            if tag == "profiled":
                cmd.append("--profile-decisions")
        with (games / (tag + ".log")).open("x") as log:
            started = time.monotonic_ns()
            proc = subprocess.run(
                cmd,
                cwd=project,
                env=dict(os.environ, LP_NUM_THREADS="1", POLARS_MAX_THREADS="1"),
                stdout=log,
                stderr=subprocess.STDOUT,
                check=False,
            )
            ended = time.monotonic_ns()
        rec = {
            "slot": tag,
            "role": role,
            "date": day or JULY,
            "notebook": identities[role],
            "host": host,
            "start_ns": started,
            "end_ns": ended,
            "exit": proc.returncode,
        }
        info.write_text(json.dumps(rec, indent=2) + "\n")
        print(tag, proc.returncode, flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "maze":
        maze(*(Path(x).resolve() for x in sys.argv[2:6]), sys.argv[6])
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("work", type=Path)
        parser.add_argument("project", type=Path)
        parser.add_argument("kit", type=Path)
        parser.add_argument("host", choices=("mac", "linux", "holdout"))
        parser.add_argument("--recorded-control", type=Path)
        args = parser.parse_args()
        jobs(
            args.work.resolve(),
            args.project.resolve(),
            args.kit.resolve(),
            args.host,
            args.recorded_control,
        )
