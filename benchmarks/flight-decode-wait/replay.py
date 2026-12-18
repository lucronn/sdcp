"""Compare full callback costs on identical ordered public organizer observations."""

import argparse
import itertools
import json
import sys
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import asdict
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from threading import Event, Thread
from time import perf_counter_ns, process_time_ns


def digest(value):
    return sha256(
        json.dumps(value, separators=(",", ":"), sort_keys=True).encode()
    ).hexdigest()


def contestant(path, identity, alias):
    assert sha256(path.read_bytes()).hexdigest() == identity
    spec = spec_from_file_location(alias, path)
    module = module_from_spec(spec)
    sys.modules[alias] = module
    spec.loader.exec_module(module)
    return module.Agent


def inputs(capture):
    from gga.protocol import Observation, ToolSpec

    pictures = {}

    def image(key):
        if key not in pictures:
            data = (capture / "images" / (key + ".jpg")).read_bytes()
            assert sha256(data).hexdigest() == key
            pictures[key] = data
        return pictures[key]

    result = []
    for line in (capture / "turns.jsonl").read_bytes().splitlines():
        row = json.loads(line)
        obs = row["obs"]
        obs["image"] = image(obs["image"])
        for name in ("frames", "history"):
            obs[name] = [(t, image(key)) for t, key in obs[name]]
        result.append(
            (Observation(**obs), [ToolSpec(**t) for t in row["tools"]], row["action"])
        )
    assert len(result) > 1 and all(
        a[0].frame < b[0].frame for a, b in itertools.pairwise(result)
    )
    return result


def compare(agent_cls, sequence):
    agent = agent_cls()
    returns = []
    walls = []
    started = process_time_ns()
    try:
        for obs, tools, expected in sequence:
            before = perf_counter_ns()
            action = agent.step(obs, tools)
            walls.append(perf_counter_ns() - before)
            returns.append(action)
    finally:
        if agent.frame_decoder is not None:
            agent.frame_decoder.shutdown()
    # Include any outstanding background work in process CPU.
    cpu = process_time_ns() - started
    actions = [asdict(action) for action in returns]
    for action, (obs, _, expected) in zip(actions, sequence, strict=True):
        if action != expected:
            raise ValueError(f"Returned action differs at frame {obs.frame}")
    return {"wall_ns": walls, "process_cpu_ns": cpu, "actions": digest(actions)}


def blocked_cases(agent_cls, sequence):
    # Exercise both outcomes of Future.cancel() without waiting for a sleeping worker.
    agent = agent_cls()
    read = agent.pointer_positions
    example = []

    def observe(obs, point, *, decoded=None):
        positions = read(obs, point, decoded=decoded)
        if len(set(positions)) > 1:
            example.append((obs, point, positions))
        return positions

    agent.pointer_positions = observe
    try:
        for obs, tools, _ in sequence:
            agent.step(obs, tools)
            if example:
                break
    finally:
        if agent.frame_decoder is not None:
            agent.frame_decoder.shutdown()
    [(obs, point, expected)] = example
    assert read(obs, point) == expected
    queued = Future()
    started, release, returned = Event(), Event(), Event()
    with ThreadPoolExecutor(max_workers=1) as pool:

        def held_decode():
            started.set()
            release.wait()
            raise AssertionError("stalled worker result must not be read")

        running = pool.submit(held_decode)
        assert started.wait(5)
        results = []

        def decide():
            for future in (queued, running):
                results.append(read(obs, point, decoded=future))
            returned.set()

        thread = Thread(target=decide, daemon=True)
        thread.start()
        try:
            assert returned.wait(2), "waited on an unfinished future"
            assert (
                queued.cancelled()
                and running.running()
                and results == [expected, expected]
            )
        finally:
            release.set()
            if not queued.done():
                queued.set_exception(RuntimeError("end blocked-worker test"))
            thread.join(5)
    return {
        "queued": True,
        "running": True,
        "frame": obs.frame,
        "distinct_positions": len(set(expected)),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("official", "runtime", "candidate", "output"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("captures", type=Path, nargs="+")
    args = parser.parse_args()
    ids = json.loads((Path(__file__).with_name("identity.json")).read_bytes())
    sys.path[:0] = [str(args.runtime.resolve()), str(args.official.resolve())]
    choices = {
        "parent": contestant(
            args.runtime / "agent.py", ids["parent_agent"], "parent_flight"
        ),
        "candidate": contestant(
            args.candidate, ids["candidate_agent"], "candidate_flight"
        ),
    }
    recordings = {path.parent.name: inputs(path) for path in args.captures}
    assert len(recordings) == len(args.captures)
    stress = blocked_cases(choices["candidate"], next(iter(recordings.values())))
    pairs = []
    for i in range(6):
        order = list(choices) if i % 2 else list(reversed(choices))
        sample = {}
        for role in order:
            sample[role] = {
                key: compare(choices[role], sequence)
                for key, sequence in recordings.items()
            }
        if i:
            pairs.append({"order": order, "sample": sample})
    with args.output.open("x") as file:
        json.dump({"blocked": stress, "pairs": pairs}, file, separators=(",", ":"))


if __name__ == "__main__":
    main()
