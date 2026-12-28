"""Compare paired timing traces and reject changes in the recorded decisions."""
from argparse import ArgumentParser
import json
from math import ceil
from pathlib import Path
from statistics import median

from replay import PARENT, RECORDINGS, pin, read


def stats(samples):
    values = sorted(samples)
    assert all(type(t) is int and t > 0 for t in values)
    result = {f"p{p}": round(values[ceil(p * len(values) / 100) - 1] / 1e6, 4) for p in (95, 99)}
    return dict(**result, count=len(values), median=round(median(values) / 1e6, 4),
                max=round(max(values) / 1e6, 4), total=round(sum(values) / 1e6, 4))


def times(runs):
    decisions = [row for run in runs for game in run["games"] for row in game["timings"]]
    return {label: stats(row[i] for row in decisions) for i, label in [(1, "thread_ms"), (2, "elapsed_ms")]}


def compare(folder):
    paths = {name: folder / f"run-{name}.json" for name in ("a1", "b1", "b2", "a2")}
    runs = {name: read(path) for name, path in paths.items()}
    reference = runs["a1"]
    candidate = runs["b1"]["notebook"]
    assert reference["notebook"] == PARENT and candidate != PARENT
    assert [game["name"] for game in reference["games"]] == list(RECORDINGS.values())
    assert sum(game["decisions"] for game in reference["games"]) == 1189
    environment = {k: reference[k] for k in ("platform", "python", "pillow", "helpers", "columns")}

    profiles = {"a": read(folder / "profile-a.json"), "b": read(folder / "profile-final.json")}
    for name, run in (runs | profiles).items():
        assert run["notebook"] == (PARENT if name[0] == "a" else candidate)
        assert all(run[key] == value for key, value in environment.items())
        assert bool(run["calls"]) == (name in profiles)
        for game, expected in zip(run["games"], reference["games"], strict=True):
            for key in ("name", "result", "replies", "gaps", "decisions", "seed"):
                assert game[key] == expected[key]
            frames = [row[0] for row in game["timings"]]
            missing = {item["issued"] + 4 for item in game["gaps"]}
            assert frames == [i for i in range(4, 600, 4) if i not in missing]
            assert len(frames) == game["decisions"]

    per_run = {name: dict(**times([run]), sha256=pin(paths[name])) for name, run in runs.items()}
    pooled = {label: times([run for name, run in runs.items() if name.startswith(label)]) for label in ("a", "b")}
    reductions = {}
    for clock, before in pooled["a"].items():
        after = pooled["b"][clock]
        reductions[clock] = {k: round(100 * (1 - after[k] / before[k]), 3)
                             for k in ("median", "p95", "p99", "max", "total")}
    stalls = []
    for i, game in enumerate(reference["games"]):
        for gap in game["gaps"]:
            frame = gap["issued"]
            samples = {key: next(row[1:] for row in run["games"][i]["timings"] if row[0] == frame)
                       for key, run in runs.items()}
            stalls.append(dict(name=game["name"], **gap, replay_thread_and_elapsed_ns=samples))
    assert len(stalls) == 3
    measurements = {k: dict(calls=p["calls"], inclusive_cpu_ns=p["inclusive_cpu_ns"]) for k, p in profiles.items()}
    gains = reductions["thread_ms"]
    passed = gains["total"] >= 25 and gains["p95"] >= 10
    return dict(control=PARENT, challenger=candidate, environment=environment, per_run=per_run, pooled=pooled,
                reduction_percent=reductions, historical_stalls=stalls, separate_profiles=measurements, passed=passed)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("traces", type=Path)
    report = compare(cli.parse_args().traces)
    print(json.dumps(report, indent=2, allow_nan=False))
    if not report["passed"]:
        raise SystemExit(1)
