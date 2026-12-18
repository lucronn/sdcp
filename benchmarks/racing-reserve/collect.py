"""Save the organizer result, original opening JPEGs and both unmodified action journals."""

import gzip
import json
import shutil
import sys
from hashlib import sha256
from pathlib import Path


def collect(source, destination, expected):
    receipt = json.loads((source / "practice.json").read_bytes())
    runtime = source / "notebook"
    ready = json.loads((runtime / "listening.json").read_bytes())
    agent = sha256((runtime / "agent.py").read_bytes()).hexdigest()
    assert (
        ready["notebook_sha256"] == receipt["notebook_sha256"] == expected
        and agent == receipt["source_sha256"]
    )
    assert (runtime / "race_resize_v1.so").stat().st_size > 0
    summary = dict(
        notebook=expected,
        agent=agent,
        resize=sha256((runtime / "race_resize_v1.so").read_bytes()).hexdigest(),
        ready_ns=(runtime / "listening.json").stat().st_mtime_ns,
        end_ns=(source / "practice.json").stat().st_mtime_ns,
    )
    destination.mkdir(parents=True, exist_ok=True)
    for name in (
        "practice.json",
        "gga_run_details.json",
        "submission.parquet",
        "race-peak.jpg",
    ):
        shutil.copyfile(source / name, destination / name)
    shutil.copytree(source / "opening", destination / "opening", dirs_exist_ok=True)
    for name in ("decision-timings.jsonl", "turns.jsonl"):
        (destination / (name + ".gz")).write_bytes(
            gzip.compress((source / name).read_bytes(), mtime=0)
        )
    (destination / "entrant.json").write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    collect(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3])
