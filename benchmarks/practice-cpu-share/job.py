"""Record the effective Linux service configuration around one real practice invocation."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time

def snapshot(group):
    proc = Path("/proc")
    cpu = (proc / "stat").read_text().splitlines()[0].split()[1:]
    return dict(
        monotonic_ns=time.monotonic_ns(),
        cpu_ticks=list(map(int, cpu)),
        guest_cpu_pressure=(proc / "pressure/cpu").read_text(),
        job_cpu_stat=(group / "cpu.stat").read_text(),
        job_cpu_pressure=(group / "cpu.pressure").read_text(),
        cpu_weight=int((group / "cpu.weight").read_text()),
        cpu_max=(group / "cpu.max").read_text().strip(),
        affinity=sorted(os.sched_getaffinity(0)),
    )

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    parser.add_argument("weight", type=int)
    parser.add_argument("notebook", type=Path)
    parser.add_argument("args", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    relative = Path(Path("/proc/self/cgroup").read_text().strip().split("::", 1)[1])
    group = Path("/sys/fs/cgroup") / relative.relative_to("/")
    assert relative.parent == Path("/user.slice/user-1000.slice") and relative.suffix == ".service"
    identity = sha256(args.notebook.read_bytes()).hexdigest()
    assert identity == "b97c4859c12bda3a5866e28c88f2c07d55bf1e3e12b53c5bdaa8394cdd60f29b"
    start = snapshot(group)
    assert start["cpu_weight"] == args.weight and start["cpu_max"] == "max 100000"
    assert start["affinity"] == [0,1,2,3] and os.getuid() == 1000
    record = dict(unit=relative.name, parent=str(relative.parent), uid=os.getuid(),
                  notebook_sha256=identity, start=start)
    args.receipt.write_text(json.dumps(record, indent=2) + "\n")
    result = subprocess.run([sys.executable, *args.args])
    record.update(end=snapshot(group), exit=result.returncode)
    args.receipt.write_text(json.dumps(record, indent=2) + "\n")
    return result.returncode

if __name__ == "__main__":
    sys.exit(main())
