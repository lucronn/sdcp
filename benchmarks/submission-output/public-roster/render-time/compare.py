"""Compare four real maze runs using the SDK receipts, pictures and two clocks."""

import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

import polars as pl
from PIL import Image

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[2]
sys.path[:0] = [str(BENCH / path) for path in ("decision-timing/notebook-cpu", "maze-exits")]
from check import clock_trace, contents, records
from maze_pixels import counters


def seconds(ns):
    return round(ns / 1_000_000_000, 4)


def overlap(left, right):
    i = j = total = 0
    while i < len(left) and j < len(right):
        a, b = left[i]
        c, d = right[j]
        total += max(0, min(b, d) - max(a, c))
        if b <= d:
            i += 1
        else:
            j += 1
    return total


def check_run(archive):
    files = contents(archive)

    def read(key):
        return json.loads(files[key])

    clock = read("browser-clock.json")
    meta = clock["metadata"]
    selected = json.loads((BENCH / "growing-trail/vacated/identity.json").read_bytes())["candidate"]
    assert meta["notebook"] == selected
    assert meta["driver"] == sha256((HERE / "measure.py").read_bytes()).hexdigest()
    episode = read("practice.json")
    (raw,) = read("gga_run_details.json")["per_game_results"]
    (score_row,) = pl.read_parquet(BytesIO(files["submission.parquet"])).to_dicts()
    assert raw["game_id"] == score_row["game_id"] == episode["game"] == "blarglike"
    assert raw["normalized_score"] == score_row["score"] and raw["score"] == episode["raw_score"]
    render = raw["render_stats"]
    assert raw["elapsed_s"] == render["game_s"] == episode["game_s"]
    assert raw["seed"] == episode["seed"] and len(meta["affinity"]) == render["cpus"] == 4
    listening = read("notebook/listening.json")
    assert meta["notebook"] == listening["notebook_sha256"] == episode["notebook_sha256"]
    journal = records(files["turns.jsonl"])
    agent = records(files["notebook/agent-timings.jsonl"])
    joined = records(files["decision-timings.jsonl"])
    turns = {r["frame"]: r for r in journal}
    assert len(turns) == len(journal) == raw["steps"] == raw["cadence_stats"]["replies"]
    clock_trace(turns, agent, joined)
    first = journal[0]
    opening = files[f"opening/{first['frame']:05d}.jpg"]
    assert sha256(opening).hexdigest() == first["image_sha256"]
    best = read("best.json")
    assert sha256(files["best.jpg"]).hexdigest() == turns[best["frame"]]["image_sha256"]
    with Image.open(BytesIO(files["best.jpg"])) as image:
        assert best["score"] == counters(image)["score"] == episode["displayed_peak"]["score"]

    frames = clock["frames"]
    assert [f["after"] for f in frames] == list(range(1, round(render["game_s"] * 20) + 1))
    frame_ns = tick_ns = picture_ns = 0
    intervals = []
    for f in frames:
        (tick,), (picture,) = f["tick"], f["picture"]
        times = [f["start_ns"], *tick, *picture, f["end_ns"]]
        assert times == sorted(times) and f["after"] == f["before"] + 1
        assert not intervals or intervals[-1][1] <= times[0]
        intervals.append((times[0], times[-1]))
        frame_ns += times[-1] - times[0]
        tick_ns += tick[1] - tick[0]
        picture_ns += picture[1] - picture[0]
    player = [(e["agent_clock"]["start_ns"], e["agent_clock"]["end_ns"]) for e in agent]
    agent_ns = sum(b - a for a, b in player)
    health = dict(
        status=raw["status"], cap=render["wall_capped_s"], refused=raw["cadence_stats"]["refused"],
        dropped=raw["dropped"], errors=raw["action_errors"], player_errors=episode["agent_errors"],
    )
    assert files["notebook/server.log"].count(b"[GGA InferenceServer] Agent error:") == health["player_errors"]
    return dict(
        identity={k: meta[k] for k in ("notebook", "runner", "driver", "sdk")},
        kernel=meta["kernel"], browser=render["browser"], renderer=render["gl_renderer"],
        seed=raw["seed"], first_frame=first["frame"], opening=first["image_sha256"],
        score=best["score"], replies=len(journal), frames=len(frames), game_s=render["game_s"],
        episode_wall_s=render["episode_wall_s"], picture_stats=raw["picture_stats"], health=health,
        frame_s=seconds(frame_ns), tick_s=seconds(tick_ns), wait_for_picture_s=seconds(picture_ns),
        callback_s=seconds(agent_ns), callback_cpu_s=seconds(sum(e["agent_thread_cpu_ns"] for e in agent)),
        callback_during_frames_s=seconds(overlap(intervals, player)),
    )


def compare():
    runs = {f"{host}-{n}": check_run(HERE / f"{host}-{n}.tar.xz")
            for host, n in (("desktop", 1), ("worker", 1), ("worker", 2), ("desktop", 2))}
    pairs = []
    for n in (1, 2):
        desktop, worker = (runs[f"{host}-{n}"] for host in ("desktop", "worker"))
        for key in ("identity", "seed", "browser", "renderer"):
            assert desktop[key] == worker[key], f"Different {key} in pair {n}"
        good = all(r["health"] == dict(status="ok", cap=None, refused=0, dropped=0, errors=0, player_errors=0)
                   and r["game_s"] == 30 and r["score"] > 0 for r in (desktop, worker))
        same = (desktop["first_frame"], desktop["opening"]) == (worker["first_frame"], worker["opening"])
        ratio = worker["episode_wall_s"] / desktop["episode_wall_s"]
        pairs.append(dict(pair=n, same_opening=same, clean_full_games=good,
                          less_wall_time_pct=round(100 * (1-ratio), 2), qualifies=ratio <= 0.8 and same and good))
    pressure = {}
    limits = None
    for name in ("first-setup-memory", "small-worker-memory"):
        record = json.loads((HERE / (name + ".json")).read_bytes())
        first, last = record["first"], record["second"]
        bounds = {k: first[k] for k in ("high", "maximum", "io_max")}
        assert bounds == {k: last[k] for k in bounds}
        assert limits is None or limits == bounds
        limits = bounds
        assert last["mtime"] > first["mtime"]
        pressure[name] = dict(
            seconds=seconds(last["mtime"] - first["mtime"]),
            high_events=last["events"]["high"] - first["events"]["high"],
            major_faults=last["pgmajfault"] - first["pgmajfault"],
        )
    idle = json.loads((HERE / "desktop-idle.json").read_bytes())
    cores = idle["cpu_ticks"] / idle["ticks_per_second"] / (idle["elapsed_ns"] / 1e9)
    assert idle["mean_cores"] == round(cores, 3) and 0 <= cores <= idle["cpus"]
    machines = json.loads((HERE / "machines.json").read_bytes())
    primary, worker = machines["processes"]
    assert not primary["own_worker"] and worker["own_worker"]
    assert all(m["-accel"] == "kvm" and m["-smp"] == "4" for m in (primary, worker))
    assert worker["network"] == "none" and "readonly=on" in worker["software_drive"]
    for name, digest in machines["inputs"].items():
        path = {"rehearse.py": HERE.parent / "rehearse-20261219.py", "retain.py": HERE.parent / name}.get(name, HERE / name)
        assert sha256(path.read_bytes()).hexdigest() == digest
    return dict(qualifies=all(p["qualifies"] for p in pairs), pairs=pairs, runs=runs,
                desktop_chromium_cores=idle["mean_cores"], host_limits=limits, pressure=pressure,
                ram_mib={"desktop": int(primary["-m"]), "worker": int(worker["-m"])})


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--run", type=Path)
    args = cli.parse_args()
    print(json.dumps(check_run(args.run) if args.run else compare(), indent=2))
