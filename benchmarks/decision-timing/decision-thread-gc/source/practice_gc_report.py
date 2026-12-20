"""List collection time for measured decisions in a completed local practice run."""

import argparse
import json
from pathlib import Path


def key(clock):
    return clock["session"], clock["start_ns"], clock["end_ns"]


def interval_totals(row, timing):
    clock = timing["agent_clock"]
    if key(row) != key(clock) or any(
        row[k] != timing[k] for k in ("frame", "seconds", "ok")
    ):
        raise ValueError("Collection record belongs to a different decision")
    wall = cpu = 0
    last = clock["start_ns"]
    for span in row["intervals"]:
        start, end = span["start_ns"], span["end_ns"]
        if not last <= start <= end <= clock["end_ns"]:
            raise ValueError(
                "Collection interval outside the decision or overlapping another collection"
            )
        last = end
        if (
            span["generation"] not in (0, 1, 2)
            or min(span[k] for k in ("thread_cpu_ns", "collected", "uncollectable")) < 0
        ):
            raise ValueError("Invalid collection counters")
        wall += end - start
        cpu += span["thread_cpu_ns"]
    if cpu > timing["agent_thread_cpu_ns"] or wall > timing["agent_wall_ns"]:
        raise ValueError("Collection total exceeds its callback")
    return wall, cpu


def ms(ns):
    return round(ns / 1e6, 3)


def characterize(timing, intervals):
    wall, cpu = interval_totals(intervals, timing)
    return {
        "round_trip_ms": timing["relay_ms"],
        "callback_ms": ms(timing["agent_wall_ns"]),
        "callback_cpu_ms": ms(timing["agent_thread_cpu_ns"]),
        "collection_ms": ms(wall),
        "collection_cpu_ms": ms(cpu),
        "generations": [s["generation"] for s in intervals["intervals"]],
        "collected_objects": sum(s["collected"] for s in intervals["intervals"]),
        "uncollectable_objects": sum(s["uncollectable"] for s in intervals["intervals"]),
        "majority_of_wall": 2 * wall > timing["agent_wall_ns"],
        "majority_of_cpu": 2 * cpu > timing["agent_thread_cpu_ns"],
    }


def indexed(rows):
    by_clock = {key(row): row for row in rows}
    if len(by_clock) != len(rows):
        raise ValueError("Duplicate collection clock")
    return by_clock


def read_lines(path):
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream]


def report(run, game=None, frame=None):
    practice = json.loads((run / "practice.json").read_bytes())
    events = indexed(read_lines(run / "notebook/decision-gc.jsonl"))
    selected = []
    for episode in practice.get("episodes", [practice]):
        folder = run / episode.get("evidence_directory", ".")
        clocks = read_lines(folder / "decision-timings.jsonl")
        if len(clocks) != episode["steps"]:
            raise ValueError("Number of calls differs from the organizer receipt")
        for timer in clocks:
            clock = key(timer["agent_clock"])
            if clock not in events:
                raise ValueError("Missing collection record for an organizer decision")
            reading = characterize(timer, events.pop(clock))
            if (game is None or game == episode["game"]) and (
                frame is None or frame == timer["frame"]
            ):
                selected.append(
                    {
                        "game": episode["game"],
                        "frame": timer["frame"],
                        "ok": timer["ok"],
                        **reading,
                    }
                )
    if events:
        raise ValueError(
            "Collection records left over after the last organizer decision"
        )
    return selected


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("--game")
    parser.add_argument("--frame", type=int)
    args = parser.parse_args()
    for measurement in report(args.run, args.game, args.frame):
        print(json.dumps(measurement))
