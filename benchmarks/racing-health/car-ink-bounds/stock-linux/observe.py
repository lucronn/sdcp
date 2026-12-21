"""Sample the stock launcher from its Linux guest, outside the contest processes."""

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import time


START = re.compile(r"^\[GGA\] Game \d+/\d+: ([\w-]+) ")
FINISH = re.compile(r"^\[GGA\]\[([\w-]+)\] Finished in ")
PERIOD = 3.0


def process_role(pid):
    try:
        args = Path(f"/proc/{pid}/cmdline").read_bytes().rstrip(b"\0").split(b"\0")
    except (FileNotFoundError, PermissionError, ProcessLookupError):
        return "unreadable"
    # Chromium on Linux rewrites a child's argv as a single process title.
    # Split the flags off before taking the basename, since flags can contain paths.
    program, _, title_flags = args[0].partition(b" --")
    name = program.rsplit(b"/", 1)[-1]
    if name.startswith(b"python"):
        if b"--cells" in args and b"/rehearse.py" in args:
            return "participant"
        if b"kaggle_evaluation.gga_gateway" in args:
            return "gateway"
    if name in {b"chrome-headless-shell", b"headless_shell", b"chrome", b"chromium"}:
        kind = next((arg for arg in args if arg.startswith(b"--type=")), None)
        if kind is None and title_flags:
            match = re.search(rb"(?:^| )(--type=[\w-]+)(?: |$)", b"--" + title_flags)
            if match:
                kind = match[1]
        return {None: "browser", b"--type=renderer": "renderer",
                b"--type=gpu-process": "gpu_process"}.get(kind, "browser_other")
    return "other"


def descendants(root_pid):
    children = defaultdict(list)
    counters = {}
    for path in Path("/proc").iterdir():
        if not path.name.isdecimal():
            continue
        try:
            tail = (path / "stat").read_bytes().rsplit(b") ", 1)[1].split()
        except (FileNotFoundError, PermissionError, ProcessLookupError):
            continue
        pid = int(path.name)
        children[int(tail[1])].append(pid)
        # Field 22 identifies a process birth. Fields 14 and 15 include all its threads.
        counters[pid] = (int(tail[19]), int(tail[11]) + int(tail[12]))
    tree = {}
    pending = [root_pid]
    while pending:
        pid = pending.pop()
        if pid in counters:
            birth, ticks = counters[pid]
            tree[pid, birth] = (process_role(pid), ticks)
            pending.extend(children[pid])
    return tree


def guest_counters():
    cpu = Path("/proc/stat").read_text().splitlines()[0].split()[1:9]
    pressure = {}
    for resource in ("cpu", "memory", "io"):
        path = Path("/proc/pressure") / resource
        if path.exists():
            values = path.read_text().splitlines()[0].split()
            pressure[resource] = int(next(v[6:] for v in values if v.startswith("total=")))
    available = next(line.split()[1] for line in Path("/proc/meminfo").read_text().splitlines()
                     if line.startswith("MemAvailable:"))
    return {"cpu_ticks": list(map(int, cpu)), "pressure_some_us": pressure,
            "memory_available_kib": int(available)}


def game_in_log(path):
    active = None
    if path.is_file():
        for line in path.read_text(errors="replace").splitlines():
            opening = START.match(line)
            if opening:
                active = opening[1]
            finish = FINISH.match(line)
            if finish and finish[1] == active:
                active = None
    return active


def sample(pid, previous, log):
    current = descendants(pid)
    counts = Counter(role for role, _ in current.values())
    deltas = Counter()
    for key in previous.keys() & current.keys():
        old_role, before = previous[key]
        role, after = current[key]
        deltas[role if role == old_role else "role_changed"] += after - before
    return ({"game": game_in_log(log), "roles": counts, "process_ticks": deltas,
             "observer_cpu_s": round(time.process_time(), 6), **guest_counters()}, current)


def observe(root):
    root = root.resolve()
    with (root / "cpu-samples.jsonl").open("x", buffering=1) as rows, (root / "schedule.log").open("x") as out:
        def write(row):
            rows.write(json.dumps(row, separators=(",", ":"), allow_nan=False) + "\n")

        start = time.monotonic()
        write({"schema": 1, "utc": datetime.now(timezone.utc).isoformat(),
               "period_s": PERIOD, "ticks_per_s": os.sysconf("SC_CLK_TCK"),
               "available_cpus": len(os.sched_getaffinity(0))})
        capture = subprocess.Popen([root / ".venv/bin/python", "-u", root / "capture.py", root, "full"],
                                   cwd=root, stdout=out, stderr=subprocess.STDOUT)
        previous = {}
        while True:
            tick = time.monotonic()
            try:
                row, previous = sample(capture.pid, previous, root / "raw-full/gateway/process.log")
            except (OSError, ValueError, IndexError, StopIteration) as error:
                row, previous = {"sample_error": type(error).__name__}, {}
            write({"t": round(tick - start, 6), **row})
            code = capture.poll()
            if code is not None:
                write({"exit_code": code, "t": round(time.monotonic() - start, 6)})
                return code
            time.sleep(max(0, tick + PERIOD - time.monotonic()))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path, help="Prepared directory used by the unchanged stock launcher")
    raise SystemExit(observe(cli.parse_args().root))
