"""Check the Linux wait counter against sleep and two runnable tasks on one CPU."""

import json
import os
import time
from multiprocessing import get_context

from opening_probe import interval


def spin(seconds):
    end = time.perf_counter() + seconds
    while time.perf_counter() < end:
        pass


def competitor(ready):
    ready.set()
    spin(0.8)


def main():
    cpu = min(os.sched_getaffinity(0))
    os.sched_setaffinity(0, {cpu})
    spans = {}
    ctx = get_context("fork")
    with open("/proc/thread-self/schedstat", "rb", buffering=0) as sched:
        with interval(sched.fileno(), "sleep", spans):
            time.sleep(0.2)
        ready = ctx.Event()
        process = ctx.Process(target=competitor, args=(ready,))
        process.start()
        try:
            assert ready.wait(5)
            with interval(sched.fileno(), "contended", spans):
                spin(0.4)
        finally:
            process.join()
        assert process.exitcode == 0
    sleep, busy = spans["sleep"], spans["contended"]
    passed = (
        sleep["wall_ns"] - sleep["cpu_ns"] - sleep["wait_ns"] > 150_000_000
        and sleep["voluntary"] >= 1
        and busy["wait_ns"] > 35_000_000
        and busy["cpu_ns"] > 35_000_000
    )
    print(json.dumps({"cpu": cpu, "spans": spans, "passed": passed}, indent=2))
    return passed


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
