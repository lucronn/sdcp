"""Recompute the affected decisions and overall CPU from the archived step clocks."""
from argparse import ArgumentParser
import gzip
from hashlib import sha256
import json
from pathlib import Path
from statistics import median, quantiles
import subprocess
import sys

from pair_clocks import HERE, PARENT, PAIRS, ROLES, read

PINS = {"selected": read(PARENT / "package.json"), "trial": read(HERE / "package.json")}
CASES = read(PARENT / "series.json")["days"]
INDEX = read(PARENT / "series-archives.json")
GAMES = read(PARENT / "results.json")["boards"]
WINDOWS = {"dec11": 2, "dec12": 10, "dec13": 20, "dec14": 25}


def check_run(folder, role, expected):
    result = read(folder / "run.json")
    assert all(result[k] == PINS[role][k] for k in ("notebook", "agent"))
    times = read(folder / "times.json")
    assert len(times) == result["frames"] == result["matches_recorded_actions"] == 1199
    assert all(type(t) is int and t > 0 for t in times)
    assert result["total_ms"] == sum(times) / 1e6
    assert result["p95_ms"] == quantiles(times, n=100, method="inclusive")[94] / 1e6
    with gzip.open(folder / "states.json.gz") as stream:
        rows = json.load(stream)
    assert len(rows) == 1199
    if expected is not None:
        assert rows == expected, f"Different picture, board, counter, correction or move in {folder}"
    return rows, times


def check_windows(folder, case, states):
    selected = read(folder / "trace/selected/windows.json")
    trial = read(folder / "trace/trial/windows.json")
    assert len(selected) == len(trial) == WINDOWS[case]
    frames = set()
    sources = {state["jpeg"] for state in states}
    for old, new in zip(selected, trial, strict=True):
        assert old["full"] is True and new["full"] is False
        assert dict(old, full=False) == new
        assert new["source"] in sources and len(bytes.fromhex(new["rgb"])) == 32
        left, top, right, bottom = new["box"]
        assert all(v % 24 == 0 for v in new["box"])
        assert 0 <= left < right <= 720 and right-left <= 120
        assert 0 <= top < bottom <= 480 and bottom-top == 24
        assert new["frame"] in range(4, 4800, 4)
        frames.add(new["frame"])
    return sorted(frames), sum((r["box"][2] - r["box"][0]) * 24 for r in trial)


def inspect_case(folder, case, host, reference, totals):
    receipt = read(folder / "clock.json")
    camera = INDEX["pairs"]["ubuntu-" + case + "-trial"]["trial-decisions.zst"]
    assert receipt["camera"] == INDEX["files"][camera]["sha256"]
    assert receipt["host"] == host
    assert receipt["orders"] == [list(ROLES if i % 2 == 0 else ROLES[::-1]) for i in range(PAIRS)]
    states = reference.get(case)
    for role in ROLES:
        states, _ = check_run(folder / "trace" / role, role, states)
    reference[case] = states
    for n, row in enumerate(states, 1):
        assert row["frame"] == n * 4 and row["action"] == row["recorded"]
        assert len(bytes.fromhex(row["jpeg"])) == 32
    peak = GAMES[case]["trial"]["peak"]
    pictured = states[peak["frame"] // 4 - 1]
    assert pictured["jpeg"] == peak["sha256"]
    assert max(s["hud"].get("score", 0) for s in states) == peak["score"] == pictured["hud"]["score"]
    frames, pixels = check_windows(folder, case, states)
    frame_ids = [frame // 4 - 1 for frame in frames]
    for pair in range(PAIRS):
        for role in ROLES:
            _, times = check_run(folder / str(pair + 1) / role, role, states)
            totals[role][pair]["all"].extend(times)
            totals[role][pair]["affected"].extend(times[i] for i in frame_ids)
    return dict(peak=peak["score"], replies=len(states), affected_frames=frames,
                corrections=sum(len(s["corrections"]) for s in states),
                requests=WINDOWS[case], pixels=pixels, camera=receipt["camera"],
                states_sha256=sha256(json.dumps(states, sort_keys=True).encode()).hexdigest())


def summarize(runs):
    clocks = []
    for run in runs:
        assert len(run["all"]) == 4796 and len(run["affected"]) > 0
        tails = quantiles(run["all"], n=100, method="inclusive")
        clocks.append(dict(total_ms=sum(run["all"]) / 1e6, affected_ms=sum(run["affected"]) / 1e6,
                           p95_ms=tails[94] / 1e6, p99_ms=tails[98] / 1e6))
    return dict(pairs=clocks, median={k: median(row[k] for row in clocks) for k in clocks[0]})


def verify(root, host, reference):
    for role in ROLES:
        log = (root / (role + "-tests.txt")).read_text()
        assert f"Ran {PINS[role]['installed_tests']} tests in " in log
        assert "skipped" not in log and log.rstrip().endswith("OK")
    totals = {role: [dict(all=[], affected=[]) for _ in range(PAIRS)] for role in ROLES}
    games = {case: inspect_case(root / "evidence" / case, case, host, reference, totals)
             for case in CASES}
    timing = {role: summarize(runs) for role, runs in totals.items()}
    old, new = (timing[role]["median"] for role in ROLES)
    saving = {key: 100 * (1 - new[key] / old[key]) for key in ("total_ms", "affected_ms")}
    live = json.loads(subprocess.check_output([sys.executable, "-B", HERE / "live.py", root / "live"]))
    passed = saving["affected_ms"] >= 20 and saving["total_ms"] >= -2 and live["passed"]
    return dict(passed=passed, affected=sum(len(g["affected_frames"]) for g in games.values()),
                games=games, timing=timing, percent_saved=saving, live=live)


def report(mac, ubuntu):
    reference = {}
    hosts = dict(mac=verify(mac, "Darwin", reference), ubuntu=verify(ubuntu, "Linux", reference))
    assert hosts["mac"]["games"] == hosts["ubuntu"]["games"]
    return dict(selected=PINS["selected"]["notebook"], trial=PINS["trial"]["notebook"],
                hosts=hosts, passed=all(r["passed"] for r in hosts.values()))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("mac", type=Path)
    parser.add_argument("ubuntu", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Enable assertions to check the measurements")
    value = report(args.mac, args.ubuntu)
    if args.check:
        assert value == read(HERE / "results.json")
        print("Verified both machines, 4,796 actions per replay and both practice pairs")
    else:
        print(json.dumps(value, indent=2, allow_nan=False))
