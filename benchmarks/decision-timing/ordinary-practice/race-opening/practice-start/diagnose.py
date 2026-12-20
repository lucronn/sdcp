"""Run one independent warmup timing after all eight ordinary games on this host."""

import json
import os
import shutil
import subprocess
import sys
import time
from hashlib import sha256
from pathlib import Path

from play import ORDER, SELECTED


def diagnose(project, official, work):
    jobs = work / "games"
    assert all(
        (jobs / f"{i:02}-{tag}.json").is_file()
        for i, pair in enumerate(ORDER, 1)
        for tag in pair
    )
    stage = work / "diagnostic"
    stage.mkdir()
    control = work / "control"
    for p in control.iterdir():
        if p.is_symlink():
            (stage / p.name).symlink_to(p.resolve())
    old = (control / "practice_notebook.py").read_text()
    anchor = "    from kaggle_evaluation.core import relay\n\n    observers = {}"
    assert old.count(anchor) == 1
    changed = old.replace(
        anchor,
        anchor.replace(
            "    observers",
            "    from hold_clock import instrument\n    instrument()\n\n    observers",
        ),
    )
    (stage / "practice_notebook.py").write_text(changed)
    shutil.copyfile(Path(__file__).with_name("hold_clock.py"), stage / "hold_clock.py")
    book = project / "runs/verified-notebooks/current.ipynb"
    assert sha256(book.read_bytes()).hexdigest() == SELECTED
    out = work / "diagnostic-game"
    cmd = [
        sys.executable,
        str(stage / "practice_notebook.py"),
        str(book),
        str(out),
        "--official",
        str(official),
        "--game",
        "off_line",
        "--minutes",
        "0.1",
        "--practice-date",
        "2026-07-23",
        "--profile-decisions",
        "--hash-frames",
        "--reuse-tool-catalog",
    ]
    with (work / "diagnostic.log").open("x") as log:
        start = time.perf_counter_ns()
        res = subprocess.run(
            cmd,
            cwd=project,
            env=dict(os.environ, LP_NUM_THREADS="1", POLARS_MAX_THREADS="1"),
            stdout=log,
            stderr=subprocess.STDOUT,
            check=False,
        )
        end = time.perf_counter_ns()
    record = {
        "notebook": SELECTED,
        "start_ns": start,
        "end_ns": end,
        "exit": res.returncode,
        "clock": time.get_clock_info("perf_counter").implementation,
    }
    (work / "diagnostic-launch.json").write_text(json.dumps(record, indent=2) + "\n")
    res.check_returncode()


if __name__ == "__main__":
    diagnose(*(Path(x).resolve() for x in sys.argv[1:]))
