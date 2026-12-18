"""Record the organizer's public flight observations and the selected agent's decoder waits."""

import argparse
import json
import os
import runpy
import sys
from dataclasses import asdict, fields
from datetime import date
from functools import wraps
from hashlib import sha256
from pathlib import Path
from time import perf_counter_ns, thread_time_ns


def instrument(agent, folder):
    images = folder / "images"
    images.mkdir(parents=True)
    rows = (folder / "turns.jsonl").open("x", buffering=1)
    seen = set()
    current = {}

    def picture(payload):
        digest = sha256(payload).hexdigest()
        if digest not in seen:
            (images / (digest + ".jpg")).write_bytes(payload)
            seen.add(digest)
        return digest

    def measure(label, fn):
        @wraps(fn)
        def wrapped(*args, **kwargs):
            start, cpu = perf_counter_ns(), thread_time_ns()
            try:
                return fn(*args, **kwargs)
            finally:
                current[label] = [start, perf_counter_ns(), thread_time_ns() - cpu]

        return wrapped

    prepare = agent.prepare_flight_frame

    class ObservedFuture:
        def __init__(self, future):
            self.future = future

        def result(self, *args, **kwargs):
            current["ready_at_read"] = self.future.done()
            return measure("result", self.future.result)(*args, **kwargs)

        def __getattr__(self, name):
            return getattr(self.future, name)

    def prepare_frame(obs):
        future = prepare(obs)
        return ObservedFuture(future) if future is not None else None

    agent.prepare_flight_frame = measure("prepare", prepare_frame)
    agent.choose = measure("choice", agent.choose)
    agent.pointer_positions = measure("positions", agent.pointer_positions)
    participant = measure("step", agent.step)

    def step(obs, tools):
        current.clear()
        action = participant(obs, tools)
        data = {f.name: getattr(obs, f.name) for f in fields(obs)}
        data["image"] = picture(obs.image)
        for name in ("frames", "history"):
            data[name] = [[t, picture(jpeg)] for t, jpeg in data[name]]
        rows.write(
            json.dumps(
                {
                    "obs": data,
                    "action": asdict(action),
                    "timing": dict(current),
                    "tools": [asdict(t) for t in tools],
                },
                separators=(",", ":"),
            )
            + "\n"
        )
        return action

    agent.step = step
    return agent


def main():
    if sys.argv[1].startswith("--serve"):
        project = Path(os.environ["SDCP_FLIGHT_PROJECT"])
        sys.path[:0] = [str(project), os.environ["SDCP_FLIGHT_ORGANIZER"]]
        from kaggle_evaluation.gga import gga_inference_server

        load = gga_inference_server._load_agent

        def observed(*args, **kwargs):
            return instrument(
                load(*args, **kwargs), Path(os.environ["SDCP_FLIGHT_CAPTURE"])
            )

        gga_inference_server._load_agent = observed
        runpy.run_path(str(project / "practice_notebook.py"), run_name="__main__")
        return

    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("project", "official", "notebook", "output"):
        parser.add_argument(arg, type=lambda s: Path(s).resolve())
    args = parser.parse_args()
    sys.path[:0] = [str(args.project), str(args.official)]
    import practice_notebook

    os.environ.update(
        SDCP_FLIGHT_PROJECT=str(args.project),
        SDCP_FLIGHT_ORGANIZER=str(args.official),
        SDCP_FLIGHT_CAPTURE=str(args.output / "capture"),
    )
    practice_notebook.__file__ = __file__
    args.games = "asteroid_capitalist"
    args.minutes = 0.5
    args.practice_date = date(2026, 3, 11)
    args.hash_frames = args.profile_decisions = args.reuse_tool_catalog = True
    practice_notebook.practice(args, args.official)


if __name__ == "__main__":
    main()
