"""Sample guest pressure and the game's actual temporary mount outside the participant."""

import argparse
import errno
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


def process_memory():
    """Largest individual browser RSS and the notebook process RSS, in KiB."""
    browser_rss, notebook_rss = [], []
    for folder in Path("/proc").glob("[0-9]*"):
        try:
            name = (folder / "comm").read_text().strip()
            if name.startswith(("chrom", "headless_shell")):
                group = browser_rss
            elif name.startswith("python") and (folder / "cmdline").read_bytes().split(b"\0")[1:3] == [b"/rehearse.py", b"--cells"]:
                group = notebook_rss
            else:
                continue
            for line in (folder / "status").read_text().splitlines():
                if line.startswith("VmRSS:"):
                    group.append(int(line.split()[1]))
                    break
        except (FileNotFoundError, ProcessLookupError):
            continue
    return dict(largest_browser_kib=max(browser_rss, default=None),
                notebook_kib=max(notebook_rss, default=None))


def chrome_mounts(proc_root=Path("/proc")):
    mounts = set()
    processes = 0
    departed = 0
    for folder in proc_root.glob("[0-9]*"):
        try:
            name = (folder / "comm").read_text().strip()
            if not name.startswith(("chrom", "headless_shell")):
                continue
            processes += 1
            for line in (folder / "mountinfo").read_text().splitlines():
                spec, file_system = line.split(" - ", 1)
                if spec.split()[4] == "/tmp":
                    mounts.add(file_system.split()[0])
        except OSError as exc:
            # A process that is exiting can still have a comm entry after its
            # mount namespace is gone. Linux returns EINVAL for mountinfo then.
            if exc.errno not in (errno.ENOENT, errno.ESRCH, errno.EINVAL):
                raise
            departed += 1
    return sorted(mounts), processes, departed


def snapshot(log):
    memory, stats = values("/proc/meminfo"), values("/proc/vmstat")
    mounts, browsers, departed = chrome_mounts()
    output = log.read_text(errors="replace") if log.exists() else ""
    return dict(
        boot_ns=time.monotonic_ns(), utc_ns=time.time_ns(), game_started="[GGA] Game 1/1:" in output,
        evaluation_complete="[GGA Gateway] Evaluation complete" in output,
        logged_relaunches=output.count(": the browser crashed and was relaunched;"),
        logged_replays=output.count("; playing it once more."),
        mem_kib={k: memory[k] for k in ("MemTotal", "MemAvailable", "Shmem", "SwapTotal", "SwapFree")},
        vm={k: stats[k] for k in ("pgmajfault", "pgscan_direct", "pgscan_kswapd", "pswpin", "pswpout", "oom_kill")},
        memory_pressure_us=pressure("memory"), io_pressure_us=pressure("io"),
        temp_mounts=mounts, browser_processes=browsers, departed_processes=departed,
    )


def sample(work, destination):
    stopping = False

    def stop(*_):
        nonlocal stopping
        stopping = True

    signal.signal(signal.SIGTERM, stop)
    log = work / "gateway/process.log"
    with destination.open("x", buffering=1) as stream:
        count = 0
        while True:
            row = snapshot(log)
            if count % 5 == 0:
                row["process_rss"] = process_memory()
            print(json.dumps(row, separators=(",", ":")), file=stream)
            if stopping:
                return
            count += 1
            time.sleep(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    sample(args.work, args.destination)
