"""Sample the calling Linux thread's scheduler counters on ordinary practice RPCs."""
import os
from threading import get_native_id
from time import perf_counter_ns, thread_time_ns

import rpc_probe


def stamp(row, key):
    start = perf_counter_ns()
    tid = get_native_id()
    with open("/proc/thread-self/schedstat", "rb") as source:
        execution, waiting, slices = map(int, source.read().split())
    cpu = thread_time_ns()
    end = perf_counter_ns()
    row[key] = [end, cpu]
    row.setdefault("scheduler", {})[key] = [start, end, os.getpid(), tid, execution, waiting, slices]


def install():
    rpc_probe.stamp = stamp
