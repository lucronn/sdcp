"""Replay the stock organizer's files and the external Linux thread observations."""
import argparse
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import tarfile
from tempfile import TemporaryDirectory

if __package__:
    from .prepare import HERE, WORKER, prepare
else:
    from prepare import HERE, WORKER, prepare

sys.path.insert(0, str(WORKER))
from check_trials import ROSTER, audit_file, entry_modes, guest_pressure, read, scheduled_points

SELECTION = ROSTER.parents[1] / "falling-blocks/placement/rotation"
ORDER = ("default-1", "two-1", "two-2", "default-2")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def sources(folder):
    machine = read(folder / "machine.json")
    earlier = read(WORKER / "software-reads/cached-machine.json")
    for key in ("qemu", "gates", "launcher_sha256", "software_bytes", "shared_software_file",
                "qemu_has_software_open", "soft_limit", "hard_limit"):
        assert machine[key] == earlier[key], key
    assert all(v["exit_code"] == 0 for v in machine["gates"].values()) and len(machine["gates"]) == 6
    flags = read(folder / "software-flags.json")
    assert flags and all(f & 3 == 0 and not f & 0o40000 for f in flags)
    files = machine["input_files"]
    with TemporaryDirectory() as tmp:
        dest = Path(tmp)
        prepare(dest)
        for name in ("worker.sh", "rehearse.py"):
            assert files[name] == digest(dest / name)
    for name in ("measure.py", "capture.sh", "retain.py", "guest_pressure.py"):
        assert files[name] == earlier["input_files"][name]
    for name in ("schedule.tsv", "raster_tasks.py"):
        assert files[name] == digest(HERE / name)
    identity = read(SELECTION / "identity.json")["candidate"]
    assert files["entry.ipynb"] == identity
    assert files["notebook.sha256"] == sha256((identity + "\n").encode()).hexdigest()
    return files["rehearse.py"]


def raster_observations(samples, setting):
    """Keep thread pool widths and multiplicity separate when Mesa creates several pools."""
    rows = [s for s in samples if s["phase"] == "game"]
    assert rows and samples[-1]["phase"] == "end"
    assert all(a["mono_ns"] < b["mono_ns"] for a, b in zip(samples, samples[1:]))
    observed = Counter()
    environments = set()
    for row in rows:
        for proc in row["processes"]:
            if not proc["gpu"]:
                continue
            environments.add(tuple(proc["lp_num_threads"]))
            indexes = {int(name.split("-")[-1]): n for name, n in proc["tasks"].items()
                       if re.fullmatch(r"llvmpipe-\d+", name)}
            if indexes:
                assert set(indexes) == set(range(max(indexes) + 1))
                observed[tuple(indexes[i] for i in range(len(indexes)))] += 1
    env = sorted(list(e) for e in environments)
    widths = sorted({len(pool) for pool in observed})
    return dict(game_samples=len(rows), gpu_samples_with_raster_tasks=sum(observed.values()),
                environment=env, widths=widths,
                named_tasks=[dict(per_index=list(pool), samples=n) for pool, n in sorted(observed.items())],
                setting_observed=env == ([[]] if setting is None else [[str(setting)]]))


def trial(folder, name, launcher, *, minutes=0.5, min_replies=145):
    threads = 2 if name.startswith("two-") else None
    with TemporaryDirectory() as tmp, tarfile.open(folder / (name + ".tar.xz"), "r:xz") as tape:
        assert all(m.isfile() or m.isdir() for m in tape.getmembers())
        tape.extractall(tmp, filter="data")
        root = Path(tmp)
        stock = root / "stock"
        assert (root / "launcher-exit.txt").read_text().strip() == "0"
        assert not (root / "sampler.log").read_bytes() and not (root / "raster.log").read_bytes()
        args = read(root / "argv.json")
        assert args[1:5] == ["/work/rehearse.py", "--game", "cavebots", "--minutes"]
        assert float(args[5]) == minutes
        assert args[6:-5] == (["--raster-threads", "2"] if threads else [])
        assert args[-5] == "/work/entry.ipynb" and args[-1] == "/work/" + name
        book, modes, _ = entry_modes(stock, SELECTION)
        assert read(stock / "gateway/result.json") == {"Succeeded": True}
        kit = read(stock / "kit.json")
        assert kit == dict(read(WORKER.parent / "worker-stock/kit.json"), **{"rehearse.py": launcher})
        registry = root / "requested.json"
        assert "cavebots" in read(ROSTER / "games.json")["games"]
        registry.write_text(json.dumps({"default_minutes": minutes, "games": {"cavebots": {}}}))
        report = audit_file(stock / "gateway/submission.parquet", registry=registry,
                            participant_log=stock / "participant/process.log")
        game, = report["games"]
        actual, = read(stock / "gateway/gga_run_details.json")["per_game_results"]
        assert game["game_id"] == actual["game_id"] == "cavebots"
        assert game["scheduled"] == scheduled_points(minutes * 60)
        log = (stock / "gateway/process.log").read_text()
        assert len(re.findall(r"^\[GGA\] Game 1/1: cavebots ", log, re.M)) == 1
        assert "[GGA Gateway] Evaluation complete" in log
        restarts = len(re.findall(r"^cavebots: the browser crashed and was relaunched;", log, re.M))
        guest = guest_pressure(root / "pressure.jsonl.gz")
        assert guest["observed_temp_filesystems"] == ["tmpfs"] and guest["sampled_evaluation_end"]
        with gzip.open(root / "raster.jsonl.gz", "rt") as stream:
            raster = raster_observations([json.loads(line) for line in stream], threads)
        render = actual["render_stats"]
        clean = (report["complete"] and game["replies"] >= min_replies and not restarts
                 and actual["cadence_stats"]["relaunches"] == 0 and not render.get("hangs", 0)
                 and "first_attempt" not in actual and not guest["kernel_oom_kills"])
        return dict(notebook=book["sha256"], modes=modes, seed=actual["seed"], renderer=render["gl_renderer"],
                    browser=render["browser"], cpus=render["cpus"], load_s=render["load_s"],
                    episode_wall_s=render["episode_wall_s"],
                    game=game, participant=report["participant"], restarts=restarts, raw_score=actual["score"],
                    guest=guest, raster=raster, clean=clean)


def compare(folder):
    launcher = sources(folder)
    assert (folder / "worker-exit.txt").read_text().strip() == "0"
    assert [line.split() for line in (HERE / "schedule.tsv").read_text().splitlines()] == [
        [n, "0.5", "memory", "2" if n.startswith("two-") else "default"] for n in ORDER]
    messages = (folder / "worker.log").read_text().splitlines()
    assert messages == [m for n in ORDER for m in (f"Starting {n}", f"Recorded {n} (launcher 0)")]
    terminal = read(folder / "host-exit.json")
    assert terminal["worker_exit"] == 0 and terminal["qemu_success"] and terminal["desktop_active"]
    events = terminal["qemu"]["events"]
    assert len({event["invocation"] for event in events}) == 1
    assert any(e["message_id"] == "39f53479d3a045ac8e11786248231fbf" for e in events)
    assert any(e["message_id"] == "7ad2d189f7e94e70a38c781354912448"
               and e["message"].endswith(".service: Deactivated successfully.") for e in events)
    rows = {n: trial(folder, n, launcher) for n in ORDER}
    for key in ("renderer", "browser", "cpus", "seed", "notebook"):
        assert len({r[key] for r in rows.values()}) == 1
    assert rows[ORDER[0]]["cpus"] == 4 and "llvmpipe" in rows[ORDER[0]]["renderer"]
    assert all(rows[a]["guest"]["last_ns"] < rows[b]["guest"]["first_ns"] for a,b in zip(ORDER, ORDER[1:]))
    pairs = []
    for i in (1, 2):
        default, two = rows[f"default-{i}"], rows[f"two-{i}"]
        reduction = 1 - two["episode_wall_s"] / default["episode_wall_s"]
        dr, tr = default["raster"], two["raster"]
        changed = bool(dr["widths"]) and min(dr["widths"]) > 2 and tr["widths"] == [2]
        visible = dr["setting_observed"] and tr["setting_observed"]
        pairs.append(dict(pair=i, wall_reduction_percent=round(reduction*100, 2),
                          distinct_pools_verified=changed, gpu_environment_visible_in_both=visible,
                          time_threshold_met=reduction >= .15,
                          passed=changed and visible and default["clean"] and two["clean"] and reduction >= .15))
    return dict(qualified=all(p["passed"] for p in pairs), pairs=pairs, games=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, default=HERE)
    parser.add_argument("--trial", choices=ORDER)
    args = parser.parse_args()
    answer = trial(args.folder, args.trial, sources(args.folder)) if args.trial else compare(args.folder)
    print(json.dumps(answer, indent=2))
