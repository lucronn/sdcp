"""Time identical recorded requests, keeping packet restoration and validation outside the timer."""

from contextlib import ExitStack, nullcontext
from functools import lru_cache
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
from time import thread_time_ns
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
HEALTH = HERE.parent
sys.path.insert(0, str(HEALTH / "visible-cap"))
from race_packets import CATALOG, restore


def read(p):
    return json.loads(p.read_bytes())


def save(p, value):
    p.write_text(json.dumps(value, indent=2) + "\n")


def lines(p):
    return [json.loads(l) for l in p.read_bytes().splitlines()]


REG = read(HERE / "course.json")
IDS = read(HERE / "builds.json")
ROLES = ("release", "trial")


def observations(archive, name):
    pair = archive / name
    race = pair / (name + "-release")
    audit = read(pair / "release-audit.json")
    receipt = read(race / "practice.json")
    assert audit["complete"] and (audit["matched"], audit["camera_frames"]) == (
        599,
        2396,
    )
    assert (
        receipt["notebook_sha256"] == IDS["release"]["notebook"]
        and receipt["source_sha256"] == IDS["release"]["agent"]
    )
    catalog = None
    rows = []

    @lru_cache(maxsize=None)
    def jpeg(key):
        raw = (race / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(raw).hexdigest() == key
        return raw

    for packet, turn in zip(
        lines(race / "packets.jsonl"), lines(race / "turns.jsonl"), strict=True
    ):
        catalog = packet.get(CATALOG, catalog)
        fields = restore(packet, catalog, jpeg)
        assert (
            packet["image"] == turn["image_sha256"] and fields["frame"] == turn["frame"]
        )
        rows.append(
            (SimpleNamespace(**fields), catalog, (turn["tool"], turn["params"]))
        )
    assert [obs.frame for obs, _, _ in rows] == list(range(4, 2400, 4))
    return rows


def worker(archive, players, role):
    sys.path[:0] = [str(players / role), str(players / "kit")]
    import agent
    import mask_windows

    assert sha256(Path(agent.__file__).read_bytes()).hexdigest() == IDS[role]["agent"]
    assert (
        mask_windows.native_route(True)
        and mask_windows.native_route(False)
        and mask_windows.native_windows()
    )
    caches = (
        {
            k: getattr(agent, k)
            for k in ("racing_column_geometry", "racing_row_geometry", "route_layers")
        }
        if role == "trial"
        else {}
    )
    load = lru_cache(maxsize=1)(lambda n: observations(archive, n))
    print("ready", flush=True)
    for line in sys.stdin:
        name, mode = line.split()
        rows = load(name)
        for cache in caches.values():
            cache.cache_clear()
        driver = agent.Agent()
        route = agent.track_course
        route_ns = route_calls = 0

        def counted(*args, **kwargs):
            nonlocal route_ns, route_calls
            t = thread_time_ns()
            value = route(*args, **kwargs)
            route_ns += thread_time_ns() - t
            route_calls += 1
            return value

        measured = mode == "route"
        total = 0
        with (
            patch.object(agent, "track_course", counted) if measured else nullcontext()
        ):
            for obs, catalog, expected in rows:
                start = thread_time_ns()
                action = driver.step(obs, catalog)
                total += thread_time_ns() - start
                assert (action.tool, action.params) == expected, (role, name, obs.frame)
        result = dict(matched=len(rows), total_ns=total)
        if measured:
            result.update(
                route_ns=route_ns,
                route_calls=route_calls,
                cache={k: c.cache_info()._asdict() for k, c in caches.items()},
            )
        print(json.dumps(result), flush=True)


def summarize(passes):
    medians = {r: median(p[r]["total_ns"] for p in passes) for r in ROLES}
    return dict(
        median_ms={r: round(n / 1e6, 4) for r, n in medians.items()},
        saving_pct=round(100 * (1 - medians["trial"] / medians["release"]), 3),
    )


def measure(archive, players):
    cpu = None
    if hasattr(os, "sched_setaffinity"):
        cpu = min(os.sched_getaffinity(0))
        os.sched_setaffinity(0, {cpu})
    result = {}
    with ExitStack() as stack:
        workers = {}
        for r in ROLES:
            proc = stack.enter_context(
                subprocess.Popen(
                    [sys.executable, __file__, "worker", archive, players, r],
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    text=True,
                    bufsize=1,
                )
            )
            stack.callback(proc.stdin.close)
            assert proc.stdout.readline().strip() == "ready"
            workers[r] = proc

        def call(r, name, mode):
            proc = workers[r]
            proc.stdin.write(f"{name} {mode}\n")
            proc.stdin.flush()
            return json.loads(proc.stdout.readline())

        for name in REG["timed"] + REG["replay"]:
            if name in REG["timed"]:
                warm = {r: call(r, name, "warm") for r in ROLES}
                passes = [
                    {
                        r: call(r, name, "time")
                        for r in (ROLES if i % 2 == 0 else reversed(ROLES))
                    }
                    for i in range(REG["passes"])
                ]
                result[name] = dict(warm=warm, passes=passes, **summarize(passes))
            else:
                result[name] = {}
            result[name]["geometry"] = {r: call(r, name, "route") for r in ROLES}
            print(name, result[name].get("saving_pct"), "CPU percent saved", flush=True)
    totals = {
        r: sum(
            median(p[r]["total_ns"] for p in result[n]["passes"]) for n in REG["timed"]
        )
        for r in ROLES
    }
    gain = 100 * (1 - totals["trial"] / totals["release"])
    faster = sum(result[n]["saving_pct"] > 0 for n in REG["timed"])
    return dict(
        system=platform.system(),
        arch=platform.machine(),
        python=platform.python_version(),
        cpu=cpu,
        roads=result,
        saving_pct=round(gain, 3),
        quicker_roads=faster,
        passed=gain >= REG["archive_min_pct"] and faster >= REG["quicker_roads"],
    )


if __name__ == "__main__":
    mode, archive, players, arg = sys.argv[1:]
    if mode == "worker":
        worker(Path(archive), Path(players), arg)
    elif mode == "measure":
        save(Path(arg), measure(Path(archive), Path(players)))
    else:
        raise ValueError(mode)
