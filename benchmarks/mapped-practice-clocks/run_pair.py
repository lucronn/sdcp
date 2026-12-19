"""Run and retain a standalone real organizer maze in both clock capture modes."""

import gzip
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

HERE = Path(__file__).resolve().parent


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def stage(raw, out, mode):
    run = json.loads((raw / "practice.json").read_bytes())
    assert digest(raw / "notebook/agent.py") == run["source_sha256"]
    assert (raw / "notebook/agent-timings.bin").is_file() == (mode == "mapped")
    out.mkdir(parents=True)
    for name in (
        "practice.json",
        "gga_run_details.json",
        "turns.jsonl",
        "decision-timings.jsonl",
        "notebook/agent-timings.jsonl",
        "notebook/agent-timings.bin",
    ):
        file = raw / name
        if file.exists():
            (out / (file.name + ".gz")).write_bytes(
                gzip.compress(file.read_bytes(), mtime=0)
            )
    for name in (
        "best.jpg",
        "best.json",
        "notebook/listening.json",
        "submission.parquet",
    ):
        shutil.copyfile(raw / name, out / Path(name).name)
    first = next(iter((raw / "turns.jsonl").read_bytes().splitlines()))
    frame = json.loads(first)["frame"]
    photo = raw / "opening" / f"{frame:05d}.jpg"
    assert digest(photo) == json.loads(first)["image_sha256"]
    shutil.copyfile(photo, out / "opening.jpg")


def play(host, project, kit, book, raw, output):
    spec = json.loads((HERE / "protocol.json").read_bytes())
    assert digest(book) == spec["candidate"]
    for name, expected in spec["revised"].items():
        assert digest(project / name) == expected
    raw.mkdir()
    output.mkdir()
    env = dict(os.environ, LP_NUM_THREADS="1", POLARS_MAX_THREADS="1")
    for mode in spec["host_order"][host]:
        print(host, mode, "started", flush=True)
        location = raw / mode
        flag = "--profile-decisions" if mode == "text" else "--profile-decisions-mapped"
        options = [
            "--game",
            spec["game"],
            "--minutes",
            str(spec["minutes"]),
            "--practice-date",
            spec["date"],
            *spec["options"],
            flag,
        ]
        start = time.monotonic_ns()
        with (raw / (mode + ".log")).open("x") as log:
            result = subprocess.run(
                [
                    sys.executable,
                    str(project / "practice_notebook.py"),
                    str(book),
                    str(location),
                    "--official",
                    str(kit),
                    *options,
                ],
                env=env,
                stdout=log,
                stderr=subprocess.STDOUT,
                check=False,
            )
        job = dict(
            mode=mode,
            host=host,
            options=options,
            notebook=spec["candidate"],
            start_ns=start,
            end_ns=time.monotonic_ns(),
            exit=result.returncode,
        )
        path = raw / (mode + ".job.json")
        path.write_text(json.dumps(job, indent=2) + "\n")
        print(host, mode, result.returncode, flush=True)
    failures = []
    for mode in spec["host_order"][host]:
        job_path = raw / (mode + ".job.json")
        if json.loads(job_path.read_bytes())["exit"]:
            failures.append(mode)
            continue
        with TemporaryDirectory(dir=output) as scratch:
            staged = Path(scratch) / mode
            stage(raw / mode, staged, mode)
            shutil.copyfile(job_path, staged / "job.json")
            staged.rename(output / mode)
    if failures:
        raise RuntimeError(f"Organizer failed in {failures}; retained all raw attempts")


if __name__ == "__main__":
    play(sys.argv[1], *(Path(s).resolve() for s in sys.argv[2:]))
