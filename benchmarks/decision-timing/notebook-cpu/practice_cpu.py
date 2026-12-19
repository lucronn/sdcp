"""Partition the calling Linux thread and its new practice processes on request."""

from contextlib import contextmanager
import os
import shutil


@contextmanager
def notebook_cpu(enabled):
    if not enabled:
        yield []
        return
    if not hasattr(os, "sched_getaffinity") or not hasattr(os, "sched_setaffinity"):
        raise RuntimeError("Separate notebook scheduling requires Linux CPU affinity")
    taskset = shutil.which("taskset")
    if not taskset:
        raise RuntimeError("Separate notebook scheduling requires taskset")
    original = os.sched_getaffinity(0)
    if len(original) < 2:
        raise RuntimeError("Separate notebook scheduling needs two allowed CPUs")
    player = max(original)
    gateway = original - {player}
    try:
        os.sched_setaffinity(0, gateway)
        if os.sched_getaffinity(0) != gateway:
            raise RuntimeError("The gateway did not receive the requested CPU mask")
        yield [taskset, "--cpu-list", str(player)]
    finally:
        os.sched_setaffinity(0, original)
