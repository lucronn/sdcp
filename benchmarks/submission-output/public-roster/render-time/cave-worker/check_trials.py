"""Reconcile the four storage trials with stock outputs and guest resource samples."""

import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROSTER = HERE.parents[1]
sys.path.insert(0, str(ROSTER))
from stock_check import STUDY, audit_file, entry_modes, read
from submission_output import scheduled_points
from build_worker import build

ORDER = ("memory-1", "disk-1", "disk-2", "memory-2")


def source_identity(*, solo=False):
    machine = read(HERE / ("solo-machine.json" if solo else "machine.json"))
    inputs = machine["input_files"]
    sources = {
        "guest_pressure.py": HERE
        / ("guest_pressure.py" if solo else "guest_pressure_first.py"),
        "capture.sh": HERE.parent / "capture.sh",
        "measure.py": HERE.parent / "measure.py",
        "rehearse.py": ROSTER / "rehearse-cave-worker.py",
        "retain.py": ROSTER / "retain.py",
    }
    if solo:
        sources["schedule.tsv"] = HERE / "solo-schedule.tsv"
    for name, path in sources.items():
        assert inputs[name] == sha256(path.read_bytes()).hexdigest()
    identity = read(STUDY / "identity.json")["candidate"]
    assert inputs["notebook.sha256"] == sha256((identity + "\n").encode()).hexdigest()
    body = "storage_trials.sh" if solo else "storage_trials_first.sh"
    assert inputs["worker.sh"] == sha256(build(body).encode()).hexdigest()
    assert machine["qemu_has_software_open"]
    assert (
        machine["launcher_sha256"]
        == sha256((HERE.parent / "launch.sh").read_bytes()).hexdigest()
    )
    assert machine["shared_software_file"] and machine["qemu"]["-nic"] == "none"
    assert machine["qemu"]["-smp"] == "4" and machine["qemu"]["-m"] == "1536"
    assert machine["qemu"]["-accel"] == "kvm"
    assert set(machine["gates"]) == {f"tests/verify_phase_{i}.sh" for i in range(1, 7)}
    assert all(gate["exit_code"] == 0 for gate in machine["gates"].values())
    return inputs["rehearse.py"]


def prior_journal():
    receipt = read(HERE / "prior-journal.json")
    archive = HERE / "previous-stock.tar.gz"
    assert sha256(archive.read_bytes()).hexdigest() == receipt["stock_archive"]
    previous = HERE.parent / "worker-stock"
    with tarfile.open(archive, "r:gz") as tape:
        files = {m.name: tape.extractfile(m).read() for m in tape if m.isfile()}
    assert files == {
        "stock/" + str(p.relative_to(previous)): p.read_bytes()
        for p in previous.rglob("*")
        if p.is_file()
    }
    assert (
        receipt["journal_status"] == "recovered"
        and receipt["entries"] >= receipt["kernel_entries"] > 0
    )
    return {
        "entries": receipt["entries"],
        "kernel_entries": receipt["kernel_entries"],
        "matching_events": len(receipt["events"]),
    }


def guest_pressure(path):
    with gzip.open(path, "rt") as stream:
        samples = [json.loads(line) for line in stream]
    assert len(samples) > 2
    assert all(a["boot_ns"] < b["boot_ns"] for a, b in zip(samples, samples[1:]))
    game = [s for s in samples if s["game_started"] and not s["evaluation_complete"]]
    assert len(game) >= 2, "No sampled game interval"
    first, last = game[0], game[-1]

    def change(group, key):
        values = [s[group][key] for s in game]
        assert values == sorted(values)
        return values[-1] - values[0]

    return dict(
        samples=len(game),
        sampled_evaluation_end=any(s["evaluation_complete"] for s in samples),
        first_ns=first["boot_ns"],
        last_ns=last["boot_ns"],
        interval_s=round((last["boot_ns"] - first["boot_ns"]) / 1e9, 2),
        observed_temp_filesystems=sorted({fs for s in game for fs in s["temp_mounts"]}),
        memory_total_kib=first["mem_kib"]["MemTotal"],
        min_available_kib=min(s["mem_kib"]["MemAvailable"] for s in game),
        max_shared_kib=max(s["mem_kib"]["Shmem"] for s in game),
        memory_stall_s=round(change("memory_pressure_us", "full") / 1e6, 3),
        io_stall_s=round(change("io_pressure_us", "full") / 1e6, 3),
        major_faults=change("vm", "pgmajfault"),
        pages_scanned_directly=change("vm", "pgscan_direct"),
        kernel_oom_kills=change("vm", "oom_kill"),
    )


def trial(root, name, minutes, min_replies):
    disk = name.startswith("disk")
    restore = root / "stock"
    assert (root / "launcher-exit.txt").read_text().strip() == "0"
    sampler_log = (root / "sampler.log").read_text().strip()
    sampler_error = sampler_log.splitlines()[-1] if sampler_log else None
    assert read(restore / "gateway/result.json") == {"Succeeded": True}
    book, _, _ = entry_modes(restore, STUDY)
    kit = read(restore / "kit.json")
    earlier = read(HERE.parent / "worker-stock/kit.json")
    assert {k: v for k, v in kit.items() if k != "rehearse.py"} == {
        k: v for k, v in earlier.items() if k != "rehearse.py"
    }
    assert (
        kit["rehearse.py"]
        == sha256((ROSTER / "rehearse-cave-worker.py").read_bytes()).hexdigest()
    )
    args = read(root / "argv.json")
    assert args[:5] == [
        "/home/sdcp/Projects/generalist-gaming-agent/.venv/bin/python",
        "/work/rehearse.py",
        "--game",
        "cavebots",
        "--minutes",
    ]
    assert float(args[5]) == minutes
    assert args[6:-5] == (["--gateway-disk-temp"] if disk else [])
    assert args[-1] == "/work/" + name and Path(args[-5]).stem == book["sha256"]
    registry = root / "requested-registry.json"
    assert "cavebots" in read(ROSTER / "games.json")["games"]
    registry.write_text(
        json.dumps({"default_minutes": float(args[5]), "games": {args[3]: {}}})
    )
    report = audit_file(
        restore / "gateway/submission.parquet",
        registry=registry,
        participant_log=restore / "participant/process.log",
    )
    (coverage,) = report["games"]
    (actual,) = read(restore / "gateway/gga_run_details.json")["per_game_results"]
    assert coverage["game_id"] == actual["game_id"] == "cavebots" and coverage[
        "scheduled"
    ] == scheduled_points(minutes * 60)
    timing = actual.get("render_stats") or {}
    cadence = actual.get("cadence_stats") or {}
    log = (restore / "gateway/process.log").read_text()
    assert len(re.findall(r"^\[GGA\] Game 1/1: cavebots ", log, re.M)) == 1
    restarts = len(
        re.findall(r"^cavebots: the browser crashed and was relaunched;", log, re.M)
    )
    guest = guest_pressure(root / "pressure.jsonl.gz")
    expected_mount = "ext4" if disk else "tmpfs"
    assert guest["observed_temp_filesystems"] == [expected_mount], (
        name,
        guest["observed_temp_filesystems"],
    )
    clean = (
        report["complete"]
        and coverage["replies"] >= min_replies
        and not restarts
        and cadence.get("relaunches") == 0
        and timing.get("hangs", 0) == 0
        and "first_attempt" not in actual
    )
    return dict(
        storage=expected_mount,
        notebook=book["sha256"],
        seed=actual.get("seed"),
        browser=timing.get("browser"),
        cpus=timing.get("cpus"),
        renderer=timing.get("gl_renderer"),
        raw_score=actual.get("score"),
        reading=coverage["reading"],
        seconds=coverage["elapsed_s"],
        status=coverage["status"],
        problems=coverage["problems"],
        steps=coverage["steps"],
        end_on_wall=coverage["wall_capped_s"],
        first_attempt=actual.get("first_attempt"),
        applied=coverage["replies"],
        turns_reached=coverage["played_grid_points"],
        scheduled=coverage["scheduled"],
        drops=coverage["dropped"],
        refusals=coverage["refused"],
        action_errors=coverage["action_errors"],
        callback_errors=report["participant"]["callback_errors"],
        browser_relaunches=restarts,
        episode_wall_s=timing.get("episode_wall_s"),
        sampler_error=sampler_error,
        clean=clean,
        guest=guest,
    )


def run(name, *, minutes=0.5, min_replies=145):
    with (
        tarfile.open(HERE / (name + ".tar.xz"), "r:xz") as archive,
        TemporaryDirectory() as tmp,
    ):
        assert all(m.isfile() or m.isdir() for m in archive.getmembers())
        archive.extractall(tmp, filter="data")
        return trial(Path(tmp), name, minutes, min_replies)


def compare():
    launcher = source_identity()
    journal = prior_journal()
    records = {name: run(name) for name in ORDER}
    rows = list(records.values())
    worker_exit = int((HERE / "first-worker-exit.txt").read_text())
    recorder_failures = [name for name, row in records.items() if row["sampler_error"]]
    assert worker_exit == int(bool(recorder_failures))
    for key in ("notebook", "seed", "browser", "cpus", "renderer"):
        assert rows[0][key] is not None and all(
            row[key] == rows[0][key] for row in rows
        )
    assert rows[0]["cpus"] == 4
    assert all(
        a["guest"]["last_ns"] < b["guest"]["first_ns"] for a, b in zip(rows, rows[1:])
    )
    pairs = []
    for i in (1, 2):
        control, disk = records[f"memory-{i}"], records[f"disk-{i}"]
        times = control["episode_wall_s"], disk["episode_wall_s"]
        reduction = (
            None if not all(t and t > 0 for t in times) else 1 - times[1] / times[0]
        )
        pairs.append(
            dict(
                pair=i,
                reduction_percent=None
                if reduction is None
                else round(100 * reduction, 2),
                twenty_percent=reduction is not None and reduction >= 0.20,
                memory_unfinished=control["seconds"] != 30 or control["status"] != "ok",
            )
        )
    qualifies = all(records[f"disk-{i}"]["clean"] for i in (1, 2)) and (
        all(p["twenty_percent"] for p in pairs)
        or all(p["memory_unfinished"] for p in pairs)
    )
    return dict(
        launcher=launcher,
        previous_journal=journal,
        worker_exit_code=worker_exit,
        stopped_recorders=recorder_failures,
        disk_qualified=qualifies,
        pairs=pairs,
        trials=records,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trial", choices=ORDER)
    opt = parser.parse_args()
    print(json.dumps(run(opt.trial) if opt.trial else compare(), indent=2))
