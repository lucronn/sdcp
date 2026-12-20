"""Observe Linux thread names and the one requested Mesa setting outside the gateway."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import signal
import time


def observe():
    rows = []
    for proc in Path("/proc").glob("[0-9]*"):
        try:
            name = (proc / "comm").read_text().strip()
            # Chromium can rewrite argv into a single space-separated process title.
            args = (proc / "cmdline").read_bytes()
            gpu = bool(re.search(rb"(?:^|[\x00 ])--type=gpu-process(?:[\x00 ]|$)", args))
            if not gpu and not name.startswith(("chrom", "headless_shell")):
                continue
            counts = Counter()
            for task in (proc / "task").glob("*/comm"):
                try:
                    counts[task.read_text().strip()] += 1
                except (FileNotFoundError, ProcessLookupError):
                    continue
            if not gpu and not any("llvmpipe" in t.lower() for t in counts):
                continue
            env = (proc / "environ").read_bytes().split(b"\0")
            threads = [v.decode().split("=", 1)[1] for v in env if v.startswith(b"LP_NUM_THREADS=")]
            rows.append(dict(pid=int(proc.name), gpu=gpu, lp_num_threads=threads, tasks=dict(counts)))
        except (FileNotFoundError, ProcessLookupError, PermissionError):
            continue
    return rows


def main(output, gateway):
    running = True

    def stop(*_):
        nonlocal running
        running = False

    signal.signal(signal.SIGTERM, stop)
    with output.open("x", buffering=1) as stream:
        while True:
            log = gateway.read_text(errors="replace") if gateway.is_file() else ""
            phase = "end" if "Evaluation complete" in log else "game" if "[GGA] Game 1/1" in log else "setup"
            print(json.dumps(dict(mono_ns=time.monotonic_ns(), phase=phase, processes=observe())), file=stream)
            if not running:
                break
            time.sleep(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("gateway", type=Path)
    main(**vars(parser.parse_args()))
