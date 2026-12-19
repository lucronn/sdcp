"""Read per-process CPU counters during an ordinary practice game."""
import json
import os
from pathlib import Path
import sys
import time

root = Path(sys.argv[1])
ready = json.loads((root / "notebook/listening.json").read_bytes())
ticks = os.sysconf("SC_CLK_TCK")


def snapshot():
    result = {}
    for path in Path("/proc").glob("[0-9]*/stat"):
        try:
            contents = path.read_text()
        except (FileNotFoundError, ProcessLookupError, PermissionError):
            continue
        name, rest = contents[contents.index("(") + 1:].rsplit(")", 1)
        fields = rest.split()
        result[(int(path.parent.name), int(fields[19]))] = (name, int(fields[1]), int(fields[11]) + int(fields[12]))
    return result


def frame():
    with (root / "turns.jsonl").open("rb") as f:
        f.seek(0, 2)
        f.seek(max(0, f.tell() - 16384))
        rows = f.read().splitlines()
    return next(json.loads(line)["frame"] for line in reversed(rows) if line.startswith(b"{") and line.endswith(b"}"))


first_frame = frame()
start = time.monotonic_ns()
first = snapshot()
parents = {pid: ppid for (pid, _), (_, ppid, _) in first.items()}
practice = parents[ready["pid"]]
def role(pid, name):
    ancestor = pid
    while ancestor in parents and ancestor > 1:
        if ancestor == practice:
            return "practice"
        ancestor = parents[ancestor]
    return "other Chromium" if name == "chromium" else "other processes"

time.sleep(5)
second = snapshot()
end = time.monotonic_ns()
last_frame = frame()
counts = {"practice": 0, "other Chromium": 0, "other processes": 0}
for key in first.keys() & second.keys():
    name, _, cpu = first[key]
    counts[role(key[0], name)] += second[key][2] - cpu
print(json.dumps(dict(notebook=ready["notebook_sha256"], first_frame=first_frame, last_frame=last_frame,
                     interval_ns=end-start, clock_ticks_per_second=ticks,
                     available_cpus=sorted(os.sched_getaffinity(0)), cpu_ticks=counts),indent=2))
