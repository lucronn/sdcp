"""Observe Python's cyclic collections on the worker thread inside a timed decision."""

from contextlib import contextmanager
import gc
import json
from threading import Lock, local
from time import perf_counter_ns, thread_time_ns


class DecisionCollections:
    def __init__(self, stream, session):
        self.stream = stream
        self.session = session
        self.worker = local()
        self.write_lock = Lock()

    def begin(self):
        previous = getattr(self.worker, "call", None)
        self.worker.call = {"start": None, "intervals": []}
        return previous

    def observe(self, phase, info):
        call = getattr(self.worker, "call", None)
        if call is None:
            return
        generation = info["generation"]
        if phase == "start":
            call["start"] = (generation, perf_counter_ns(), thread_time_ns())
        elif phase == "stop" and call["start"] is not None:
            cpu, ended = thread_time_ns(), perf_counter_ns()
            original, started, cpu_start = call["start"]
            call["start"] = None
            if generation == original:
                call["intervals"].append({
                    "generation": generation, "start_ns": started, "end_ns": ended,
                    "thread_cpu_ns": cpu - cpu_start, "collected": info["collected"],
                    "uncollectable": info["uncollectable"],
                })

    def finish(self, previous, frame, seconds, ok, started, ended):
        call = self.worker.call
        self.worker.call = previous
        intervals = [span for span in call["intervals"]
                     if started <= span["start_ns"] <= span["end_ns"] <= ended]
        row = dict(session=self.session, frame=frame, seconds=seconds, ok=ok,
                   start_ns=started, end_ns=ended, intervals=intervals)
        line = json.dumps(row) + "\n"
        with self.write_lock:
            self.stream.write(line)


@contextmanager
def decision_collections(path, session):
    with path.open("x", encoding="utf-8", buffering=1) as stream:
        recorder = DecisionCollections(stream, session)
        callback = recorder.observe
        gc.callbacks.append(callback)
        try:
            yield recorder
        finally:
            gc.callbacks.remove(callback)
