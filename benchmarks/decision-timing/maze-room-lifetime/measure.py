"""Replay the recorded room requests in a fresh Python process."""

import argparse
from collections import OrderedDict
from functools import partial
import gc
import gzip
from hashlib import sha256
import inspect
import json
from pathlib import Path
import sys
from time import thread_time_ns
import tracemalloc
import weakref


class Lifetimes:
    def __init__(self):
        self.active = OrderedDict()
        self.caches = []
        self.retired = []
        self.samples = []

    def board(self, room, forecast, frame):
        cache = (
            forecast.args[0]
            if isinstance(forecast, partial)
            else inspect.getclosurevars(forecast).nonlocals["value"]
        )
        assert cache.cache_info().maxsize == 32768
        if room in self.active:
            assert self.caches[self.active[room]]() is cache
            self.active.move_to_end(room)
            return
        if len(self.active) == 8:
            _, old = self.active.popitem(last=False)
            self.retired.append(old)
        self.active[room] = len(self.caches)
        self.caches.append(weakref.ref(cache))
        self.samples.append([frame, len(self.active), self.live_retired()])

    def live_retired(self):
        return sum(self.caches[i]() is not None for i in self.retired)


def play(agent, layouts, calls, check=False, observer=None):
    room = None
    for kind, frame, requested, *args in calls:
        if kind == "board":
            room = requested
            walks, forecast = agent.flower_intercept_board(layouts[room])
            if observer is not None:
                observer.board(room, forecast, frame)
        elif kind == "walk":
            assert requested == room
            row = walks[args[0]]
            if check:
                assert list(map(list, row)) == args[1]
        else:
            assert kind == "score" and requested == room
            value = forecast(args[0], args[1], args[2])
            if check:
                assert value.hex() == args[3]


def measure(runtime, workload, mode):
    sys.path.insert(0, str(runtime.resolve()))
    import agent

    data = json.loads(gzip.decompress(workload.read_bytes()))
    layouts = [tuple(bytes.fromhex(x)) for x in data["layouts"]]
    calls = data["calls"]
    gc.collect()
    source = sha256(Path(agent.__file__).read_bytes()).hexdigest()
    if mode == "cpu":
        start = thread_time_ns()
        play(agent, layouts, calls)
        return dict(agent=source, cpu_ns=thread_time_ns() - start)
    # Only the memory diagnostic postpones collection. The natural-lifetime and
    # CPU runs use the interpreter defaults and start in separate processes.
    assert gc.isenabled()
    observer = Lifetimes()
    if mode == "memory":
        gc.disable()
        tracemalloc.start()
    try:
        play(agent, layouts, calls, check=True, observer=observer)
        cache = agent.flower_intercept_board.cache_info()
        assert cache.currsize == len(observer.active) and cache.misses == len(
            observer.caches
        )
        before = observer.live_retired()
        memory = tracemalloc.get_traced_memory() if mode == "memory" else None
        gc.collect()
        after = observer.live_retired()
        remaining = tracemalloc.get_traced_memory()[0] if memory else None
        assert after == 0
        return dict(
            agent=source,
            rooms=cache.misses,
            hits=cache.hits,
            active=cache.currsize,
            evictions=len(observer.retired),
            retired_before_collection=before,
            retired_after_collection=after,
            samples=observer.samples,
            retained_bytes=memory[0] if memory else None,
            peak_bytes=memory[1] if memory else None,
            after_collection_bytes=remaining,
        )
    finally:
        if mode == "memory":
            tracemalloc.stop()
            gc.enable()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("runtime", type=Path)
    p.add_argument("workload", type=Path)
    p.add_argument("mode", choices=("memory", "normal", "cpu"))
    a = p.parse_args()
    print(json.dumps(measure(a.runtime, a.workload, a.mode)))
