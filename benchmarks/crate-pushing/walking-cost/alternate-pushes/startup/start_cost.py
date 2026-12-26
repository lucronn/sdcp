"""Measure the participant constructor in a fresh process, outside the game clock."""
import json
from pathlib import Path
import sys
from time import perf_counter_ns, thread_time_ns


def clocks():
    return perf_counter_ns(), thread_time_ns()


def elapsed(a, b):
    return {"wall_ms": (b[0] - a[0]) / 1e6, "cpu_ms": (b[1] - a[1]) / 1e6}


if __name__ == "__main__":
    source, kit = (Path(arg).resolve() for arg in sys.argv[1:])
    sys.path[:0] = [str(source), str(kit)]
    start = clocks()
    from agent import Agent
    loaded = clocks()
    player = Agent()
    ready = clocks()
    assert player.unfamiliar.brief is None
    print(json.dumps({"import": elapsed(start, loaded), "construction": elapsed(loaded, ready)}))
