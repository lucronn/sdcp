"""Time both notebook agents on identical native camera packets and check every returned action."""

import json
import platform
import subprocess
import sys
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from statistics import median
from time import perf_counter_ns, thread_time_ns

from experiment import HEALTH, HERE, read

sys.path.insert(0, str(HEALTH / "refill-reach"))
from reach import load_packets
from race_packets import CATALOG

ROADS = {"target": "pair14", "clean": "descent1"}


def replay(role, captures, pins, kit):
    ids = read(HERE / "speed-builds.json")
    source = pins / role / "player"
    sys.path[:0] = [str(source), str(kit)]
    import agent

    assert sha256(Path(agent.__file__).read_bytes()).hexdigest() == ids[role]["agent"]
    assert (
        sha256((pins / role / "player.ipynb").read_bytes()).hexdigest()
        == ids[role]["notebook"]
    )
    solve = agent.longest
    calls = []

    def timed_search(*args):
        start = thread_time_ns()
        result = solve(*args)
        calls.append((result, thread_time_ns() - start))
        return result

    agent.longest = timed_search
    result = {}
    for road, name in ROADS.items():
        race = captures / ("camera-" + road) / (name + "-player")
        assert (
            read(race / "practice.json")["notebook_sha256"]
            == ids["original"]["notebook"]
        )
        expected = list(
            map(json.loads, (race / "turns.jsonl").read_bytes().splitlines())
        )
        assert [r["frame"] for r in expected] == list(range(4, 2400, 4))
        player = agent.Agent()
        catalog = None
        events = {}
        costs = []
        for (packet, unpack), row in zip(load_packets(race), expected, strict=True):
            catalog = packet.get(CATALOG, catalog)
            obs = unpack()
            assert (obs.frame, packet["image"]) == (row["frame"], row["image_sha256"])
            calls.clear()
            wall = perf_counter_ns()
            cpu = thread_time_ns()
            action = player.step(obs, catalog)
            spent = thread_time_ns() - cpu
            wall = perf_counter_ns() - wall
            assert [action.tool, action.params] == [row["tool"], row["params"]]
            costs.append(spent)
            if calls:
                assert len(calls) == 1
                route, search = calls[0]
                events[str(obs.frame)] = {
                    "image": packet["image"],
                    "route": route,
                    "search_ns": search,
                    "step_ns": spent,
                    "wall_ns": wall,
                }
        result[road] = {
            "verified": len(costs),
            "total_step_ns": sum(costs),
            "events": events,
        }
    return result


def signature(result):
    return {
        road: {f: (e["image"], e["route"]) for f, e in row["events"].items()}
        for road, row in result.items()
    }


def summarize(rounds):
    summary = {}
    expected = signature(rounds[0]["original"])
    for run in rounds:
        for result in run.values():
            assert signature(result) == expected
            assert all(r["verified"] == 599 for r in result.values())
    for role in ("original", "ranked"):
        group = [r[role] for r in rounds]
        events = [(road, f) for road, v in expected.items() for f in v]
        measurements = {}
        for metric in ("search_ns", "step_ns", "wall_ns"):
            per_picture = [
                median(r[road]["events"][f][metric] for r in group) / 1e6
                for road, f in events
            ]
            measurements[metric.replace("_ns", "_ms")] = median(per_picture)
        measurements["total_step_ms"] = median(
            sum(v["total_step_ns"] for v in r.values()) / 1e6 for r in group
        )
        summary[role] = measurements
    return {
        "search_frames": {road: len(v) for road, v in expected.items()},
        "unique_decisions": sum(v["verified"] for v in rounds[0]["original"].values()),
        "per_frame_medians": summary,
    }


def benchmark(captures, pins, kit):
    rounds = []
    for repeat in range(6):
        order = ("original", "ranked") if repeat % 2 == 0 else ("ranked", "original")
        result = {}
        for role in order:
            result[role] = json.loads(
                subprocess.check_output(
                    [sys.executable, __file__, captures, pins, kit, "--worker", role]
                )
            )
        rounds.append(result)
        print("Replayed both notebooks, round", repeat + 1, flush=True)
    return {
        "system": platform.system(),
        "machine": platform.machine(),
        "python": platform.python_version(),
        "clock": "thread_time_ns and perf_counter_ns around Agent.step; thread_time_ns around route search",
        "rounds": rounds,
        "summary": summarize(rounds),
    }


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for name in ("captures", "pins", "kit"):
        p.add_argument(name, type=Path)
    p.add_argument("--worker", choices=("original", "ranked"))
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    paths = [getattr(a, n).resolve() for n in ("captures", "pins", "kit")]
    if a.worker:
        print(json.dumps(replay(a.worker, *paths)))
    else:
        data = benchmark(*paths)
        dest = HERE / "timings.json"
        if a.check:
            published = read(dest)
            assert summarize(published["rounds"]) == published["summary"]
            assert signature(data["rounds"][0]["original"]) == signature(
                published["rounds"][0]["original"]
            )
        else:
            dest.write_text(json.dumps(data, separators=(",", ":")) + "\n")
        print(data["summary"])
