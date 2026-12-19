"""Sample CPU used by existing Chromium processes on the desktop between contest runs."""

import json
import os
from pathlib import Path
import time


def counters():
    records = {}
    for process in Path("/proc").glob("[0-9]*"):
        try:
            if (process / "comm").read_text().strip() != "chromium":
                continue
            fields = (process / "stat").read_text().rsplit(")", 1)[1].split()
        except (FileNotFoundError, ProcessLookupError, PermissionError):
            continue
        records[(process.name, fields[19])] = int(fields[11]) + int(fields[12])
    return records


if __name__ == "__main__":
    first = counters()
    start = time.monotonic_ns()
    time.sleep(3)
    second = counters()
    duration = time.monotonic_ns() - start
    changes = [second[k] - first[k] for k in first.keys() & second.keys()]
    frequency = os.sysconf("SC_CLK_TCK")
    print(json.dumps(dict(
        kernel=os.uname().release, cpus=len(os.sched_getaffinity(0)), elapsed_ns=duration,
        ticks_per_second=frequency, matched_processes=len(changes), cpu_ticks=sum(changes),
        mean_cores=round(sum(changes) / frequency / (duration / 1e9), 3),
    ), indent=2))
