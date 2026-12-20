"""Measure complete fresh local starts against the gateway's actual input receipts."""

import json
import os
import subprocess
import sys
import time
from hashlib import sha256
from pathlib import Path

ORDER = (("control", "trial"), ("trial", "control"), ("trial", "control"), ("control", "trial"))
SELECTED = "f19c42c1d3eff8984ef680569f0da0e6548f3e8a57d96862e923ef924764d734"


def play(project, official, work):
    notebook = project / "runs/verified-notebooks/current.ipynb"
    assert sha256(notebook.read_bytes()).hexdigest() == SELECTED
    runs = work / "games"
    runs.mkdir()
    clock = time.get_clock_info("perf_counter")
    assert clock.monotonic and not clock.adjustable
    for pair, roles in enumerate(ORDER, 1):
        for role in roles:
            tag = f"{pair:02}-{role}"
            runner = work / role / "practice_notebook.py"
            out = runs / tag
            cmd = [
                sys.executable, str(runner), str(notebook), str(out), "--official", str(official),
                "--game", "off_line", "--minutes", "0.1", "--practice-date", "2026-07-23",
                "--hash-frames", "--reuse-tool-catalog", "--profile-decisions",
            ]
            env = dict(os.environ, LP_NUM_THREADS="1", POLARS_MAX_THREADS="1")
            with (runs / (tag + ".log")).open("x") as log:
                unix_start = time.time_ns()
                start = time.perf_counter_ns()
                proc = subprocess.run(cmd, cwd=project, env=env, stdout=log, stderr=subprocess.STDOUT)
                end = time.perf_counter_ns()
            marker = out / "notebook/listening.json"
            receipt = {
                "tag": tag, "runner": sha256(runner.read_bytes()).hexdigest(),
                "notebook": SELECTED, "clock": clock.implementation, "start_ns": start,
                "end_ns": end, "start_unix_ns": unix_start, "exit": proc.returncode,
                "ready_unix_ns": marker.stat().st_mtime_ns if marker.is_file() else None,
            }
            (runs / (tag + ".json")).write_text(json.dumps(receipt, indent=2) + "\n")
            print(tag, proc.returncode, flush=True)
            proc.check_returncode()


if __name__ == "__main__":
    play(*(Path(a).resolve() for a in sys.argv[1:]))
