"""Read each disposable QEMU unit's own memory events until the cgroup disappears."""
import argparse
import json
from pathlib import Path
import time

def watch(base, mode):
    unit = f"sdcp-contest-io-{mode}-20261220.service"
    group = Path("/sys/fs/cgroup/user.slice/user-997.slice") / unit
    dest = base / mode / "output"
    while not (group / "memory.events").exists():
        if (dest / "worker-exit.txt").exists():
            raise RuntimeError(f"missed running unit {unit}")
        time.sleep(1)
    with (dest / "unit-memory.jsonl").open("x", buffering=1) as stream:
        while True:
            try:
                counts = dict(l.split() for l in (group / "memory.events").read_text().splitlines())
                footprint = int((group / "memory.current").read_text())
            except FileNotFoundError:
                if not (dest / "worker-exit.txt").exists():
                    raise RuntimeError(f"{unit} disappeared before its guest receipt")
                return
            print(json.dumps(dict(host_ns=time.monotonic_ns(),current_bytes=footprint,
                                  oom_kill=int(counts["oom_kill"])),separators=(",",":")), file=stream)
            time.sleep(1)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    args = parser.parse_args()
    for label in ("direct", "cached"):
        watch(args.base, label)
