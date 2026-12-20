"""Measure the first real race callback in a Linux practice server."""

import json
import os
import resource
import sys
from contextlib import ExitStack, contextmanager
from functools import wraps
from hashlib import sha256
from pathlib import Path
from time import perf_counter_ns, thread_time_ns
from types import SimpleNamespace
from unittest.mock import patch


def sample(fd):
    ran, wait, slices = map(int, os.pread(fd, 256, 0).split())
    r = resource.getrusage(resource.RUSAGE_THREAD)
    return {
        "wall_ns": perf_counter_ns(),
        "cpu_ns": thread_time_ns(),
        "ran_ns": ran,
        "wait_ns": wait,
        "slices": slices,
        "major_faults": r.ru_majflt,
        "minor_faults": r.ru_minflt,
        "voluntary": r.ru_nvcsw,
        "involuntary": r.ru_nivcsw,
    }


@contextmanager
def interval(fd, name, spans):
    before = sample(fd)
    try:
        yield
    finally:
        after = sample(fd)
        spans[name] = {key: after[key] - before[key] for key in before}


def observed(agent, session):
    first = True
    player = sys.modules[type(agent).__module__]
    image = player.Image

    def step(obs, tools):
        nonlocal first
        if not first:
            return agent.step(obs, tools)
        first = False
        spans = {}
        with open("/proc/thread-self/schedstat", "rb", buffering=0) as sched:
            fd = sched.fileno()

            def timed(function, name):
                @wraps(function)
                def wrapper(*args, **kwargs):
                    with interval(fd, name, spans):
                        return function(*args, **kwargs)

                return wrapper

            registered = "JPEG" in image.OPEN
            initialized = image._initialized
            with ExitStack() as stack:
                for name in ("track_image", "race_colors", "race_color_tables"):
                    stack.enter_context(
                        patch.object(player, name, timed(getattr(player, name), name))
                    )
                for name in ("open", "preinit"):
                    stack.enter_context(
                        patch.object(
                            image, name, timed(getattr(image, name), "PIL." + name)
                        )
                    )
                with interval(fd, "decision", spans):
                    reply = agent.step(obs, tools)
        report = {
            "session": session,
            "frame": obs.frame,
            "jpeg": sha256(obs.image).hexdigest(),
            "jpeg_registered": registered,
            "pillow_initialized": initialized,
            "tool": reply.tool,
            "params": reply.params,
            "spans": spans,
        }
        with Path("race-opening.json").open("x") as out:
            json.dump(report, out, indent=2)
            out.write("\n")
        return reply

    return SimpleNamespace(step=step)
