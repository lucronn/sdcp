"""Trace the selected normalizer's original source lines in a fresh Linux practice pair."""
from functools import wraps
from hashlib import sha256
import inspect
import json
from pathlib import Path
import resource
import sys
from threading import local
from time import perf_counter_ns, thread_time_ns

COLUMNS = ("wall_ns", "thread_ns", "user_us", "system_us", "minor_faults", "major_faults",
           "voluntary_switches", "involuntary_switches")


def sample():
    usage = resource.getrusage(resource.RUSAGE_THREAD)
    return (perf_counter_ns(), thread_time_ns(), round(usage.ru_utime * 1e6),
            round(usage.ru_stime * 1e6), usage.ru_minflt, usage.ru_majflt, usage.ru_nvcsw,
            usage.ru_nivcsw)


def install_lines(server, stream):
    original_load = server._load_agent
    current = local()

    def load(*args, **kwargs):
        agent = original_load(*args, **kwargs)
        module = sys.modules[type(agent).__module__]
        normalizer = module.DungeonReadings.normalize
        code = normalizer.__code__
        source, first = inspect.getsourcelines(normalizer)
        metadata = dict(source=sha256(Path(code.co_filename).read_bytes()).hexdigest(), columns=COLUMNS,
                        first_line=first, lines=source)
        stream.write(json.dumps(metadata) + "\n")

        @wraps(normalizer)
        def normalize(*args, **kwargs):
            records = current.calls
            if sys.gettrace() is not None:
                raise RuntimeError("The diagnostic needs sole use of this worker's trace hook")
            base = sample()
            timeline = []
            records.append(timeline)

            def mark(label):
                reading = sample()
                timeline.append([label, [a - b for a, b in zip(reading, base)]])

            def trace(frame, event, arg):
                if frame.f_code is not code:
                    return None
                if event == "line":
                    mark(frame.f_lineno)
                elif event in ("call", "return", "exception"):
                    mark(event)
                return trace

            sys.settrace(trace)
            try:
                return normalizer(*args, **kwargs)
            finally:
                sys.settrace(None)
                mark("done")

        module.DungeonReadings.normalize = normalize
        original_step = agent.step

        def step(obs, tools):
            if not module.dungeon_brief(obs.info):
                return original_step(obs, tools)
            current.calls = []
            try:
                return original_step(obs, tools)
            finally:
                result = dict(frame=obs.frame, seconds=obs.elapsed_s, calls=current.calls)
                del current.calls
                stream.write(json.dumps(result, separators=(",", ":")) + "\n")

        agent.step = step
        return agent

    server._load_agent = load
