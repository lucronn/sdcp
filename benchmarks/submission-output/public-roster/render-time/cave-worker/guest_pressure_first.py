"""Sample guest pressure and the game's actual temporary mount outside the participant."""

import argparse
import json
from pathlib import Path
import signal
import time


def values(path):
    result = {}
    for line in Path(path).read_text().splitlines():
        key, val, *_ = line.split()
        result[key.rstrip(":")] = int(val)
    return result


def pressure(name):
    rows = Path("/proc/pressure", name).read_text().splitlines()
    return {line.split()[0]: int(line.split("total=")[1]) for line in rows}


def chrome_mounts():
    mounts = set()
    processes = 0
    for folder in Path("/proc").glob("[0-9]*"):
        try:
            name = (folder / "comm").read_text().strip()
            if not name.startswith(("chrom", "headless_shell")):
                continue
            processes += 1
            for line in (folder / "mountinfo").read_text().splitlines():
                spec, file_system = line.split(" - ", 1)
                if spec.split()[4] == "/tmp":
                    mounts.add(file_system.split()[0])
        except (FileNotFoundError, ProcessLookupError):
            pass
    return sorted(mounts), processes


def snapshot(log):
    memory, stats = values("/proc/meminfo"), values("/proc/vmstat")
    mounts, browsers = chrome_mounts()
    output = log.read_text(errors="replace") if log.exists() else ""
    return dict(
        boot_ns=time.monotonic_ns(), utc_ns=time.time_ns(), game_started="[GGA] Game 1/1:" in output,
        evaluation_complete="[GGA Gateway] Evaluation complete" in output,
        mem_kib={k: memory[k] for k in ("MemTotal", "MemAvailable", "Shmem", "SwapTotal", "SwapFree")},
        vm={k: stats[k] for k in ("pgmajfault", "pgscan_direct", "pgscan_kswapd", "pswpin", "pswpout", "oom_kill")},
        memory_pressure_us=pressure("memory"), io_pressure_us=pressure("io"),
        temp_mounts=mounts, browser_processes=browsers,
    )


def sample(work, destination):
    stopping = False

    def stop(*_):
        nonlocal stopping
        stopping = True

    signal.signal(signal.SIGTERM, stop)
    log = work / "gateway/process.log"
    with destination.open("x", buffering=1) as stream:
        while True:
            print(json.dumps(snapshot(log), separators=(",", ":")), file=stream)
            if stopping:
                return
            time.sleep(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    sample(args.work, args.destination)
