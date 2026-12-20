"""Sample the existing host memory limit while an offline rehearsal is running."""

import json
from pathlib import Path
import sys
import time


def fields(path):
    return dict(row.split() for row in path.read_text().splitlines())


def snapshot(group):
    pressure = (group/"memory.pressure").read_text().splitlines()
    return dict(utc_ns=time.time_ns(), current_bytes=int((group/"memory.current").read_text()),
                high_bytes=int((group/"memory.high").read_text()),
                memory_events={k:int(v) for k,v in fields(group/"memory.events").items()},
                major_faults=int(fields(group/"memory.stat")["pgmajfault"]),
                full_pressure_us=int(next(row for row in pressure if row.startswith("full ")).split("total=")[1]))


if __name__ == "__main__":
    group, terminal = map(Path,sys.argv[1:])
    if terminal.exists():
        raise SystemExit("The worker is already terminal")
    while True:
        print(json.dumps(snapshot(group),separators=(",",":")),flush=True)
        if terminal.exists():
            break
        time.sleep(5)
