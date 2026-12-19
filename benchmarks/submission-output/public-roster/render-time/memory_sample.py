"""Record the existing QEMU user slice's memory pressure over a short interval."""

import argparse
import json
from pathlib import Path
import time


def sample(group):
    stats = dict(line.split() for line in (group / "memory.stat").read_text().splitlines())
    events = dict(line.split() for line in (group / "memory.events").read_text().splitlines())
    return dict(
        mem_current=int((group / "memory.current").read_text()),
        high=(group / "memory.high").read_text().strip(),
        maximum=(group / "memory.max").read_text().strip(),
        events={k: int(value) for k, value in events.items()},
        anon=int(stats["anon"]), file=int(stats["file"]), pgmajfault=int(stats["pgmajfault"]),
        io_max=(group / "io.max").read_text().strip(),
        memory_pressure=(group / "memory.pressure").read_text().strip(), mtime=time.monotonic_ns(),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("group", type=Path)
    args = parser.parse_args()
    first = sample(args.group)
    time.sleep(3)
    print(json.dumps(dict(first=first, second=sample(args.group)), indent=2))
