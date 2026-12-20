"""Verify original organizer games, effective worker hardware, and both host traces."""

import argparse
from hashlib import sha256
import gzip
from importlib import import_module
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
WORKER = HERE.parent.parent
sys.path.insert(0, str(WORKER))
disk = import_module("software-reads.check")
raster = import_module("raster-threads.check")


def read(path):
    return json.loads(path.read_bytes())


def lines(path):
    with gzip.open(path, "rt") as stream:
        return [json.loads(line) for line in stream]


def machine(folder, mib):
    actual = read(folder / "machine.json")
    reference = read(WORKER / "raster-threads/machine.json")
    previous = read(HERE.parent / "cached-machine.json")
    for name in (
        "gates",
        "software_bytes",
        "soft_limit",
        "hard_limit",
        "shared_software_file",
        "qemu_has_software_open",
    ):
        assert actual[name] == reference[name], name
    assert actual["qemu"] == dict(reference["qemu"], **{"-m": str(mib)})
    assert (
        actual["devices"] == previous["devices"]
        and actual["qemu_version"] == previous["qemu_version"]
    )
    assert len(actual["gates"]) == 6 and all(
        v["exit_code"] == 0 for v in actual["gates"].values()
    )
    assert (
        actual["group"]
        == f"/user.slice/user-997.slice/sdcp-contest-cave-ram{mib}-20261220-game.service"
    )
    flags = actual["software_descriptor_flags"]
    assert flags and all(f & 3 == 0 and not f & 0o40000 for f in flags)
    schedule = sha256(b"memory-long 10 memory default\n").hexdigest()
    assert actual["input_files"] == dict(
        reference["input_files"], **{"schedule.tsv": schedule}
    )
    assert actual["input_files"]["rehearse.py"] == raster.sources(
        WORKER / "raster-threads"
    )
    standard = disk.launcher((WORKER.parent / "launch.sh").read_text(), "cached")
    assert standard.count("-smp 4 -m 1536 ") == 1
    expected = standard.replace("-smp 4 -m 1536 ", f"-smp 4 -m {mib} ")
    assert actual["launcher_sha256"] == sha256(expected.encode()).hexdigest()
    return actual


def terminal(folder, actual, interrupted):
    worker_exit = None if interrupted else int((folder / "worker-exit.txt").read_text())
    device_exit, memory_exit = map(
        int, (folder / "observer-exits.txt").read_text().split()
    )
    assert (folder / "desktop-status.txt").read_text().strip() == "active"
    messages = ["Starting memory-long"]
    if not interrupted:
        messages.append("Recorded memory-long (launcher 0)")
    assert (folder / "worker.log").read_text().splitlines() == messages
    observer_logs = {}
    for name in ("device-watch.log", "memory-watch.log"):
        observer_logs[name] = (folder / name).stat().st_size
    host = read(folder / "host.json")
    unit = actual["group"].split("/")[-1]
    events = host["events"]
    assert len({r["invocation"] for r in events}) == 1
    (started,) = [
        r for r in events if r["message_id"] == "39f53479d3a045ac8e11786248231fbf"
    ]
    if interrupted:
        end_id = "9d1aaa27d60140bd96365438aad20286"
        assert any(r["message"].endswith("code=killed, status=9/KILL") for r in events)
        assert any(
            r["message"] == unit + ": Failed with result 'signal'." for r in events
        )
    else:
        end_id = "7ad2d189f7e94e70a38c781354912448"
    (stopped,) = [r for r in events if r["message_id"] == end_id]
    assert (
        started["message"].startswith(f"Started {unit} ")
        and started["realtime_us"] < stopped["realtime_us"]
    )
    if not interrupted:
        assert stopped["message"] == unit + ": Deactivated successfully."
    with TemporaryDirectory() as temp:
        dest = Path(temp)
        for name, base in (
            ("observe.py", HERE.parent),
            ("unit_memory.py", HERE.parent),
            ("capture_machine.py", WORKER),
        ):
            shutil.copyfile(base / name, dest / name)
        subprocess.run(
            ["patch", "-s", "-p1", "-i", str(HERE / "observers.patch")],
            cwd=dest,
            check=True,
        )
        shutil.copyfile(HERE / "series.sh", dest / "series.sh")
        assert host["source_sha256"] == {
            p.name: sha256(p.read_bytes()).hexdigest() for p in dest.iterdir()
        }
    return dict(
        host_boot_id=host["host_boot_id"],
        guest_boot_id=(folder / "boot-id.txt").read_text().strip(),
        start_us=started["realtime_us"],
        stop_us=stopped["realtime_us"],
        worker_exit=worker_exit,
        device_observer_exit=device_exit,
        memory_observer_exit=memory_exit,
        observer_log_bytes=observer_logs,
    )


def host_memory(rows, first, last):
    assert len(rows) > 1 and all(
        a["host_ns"] < b["host_ns"] for a, b in zip(rows, rows[1:])
    )
    for row in rows:
        assert 0 < row["current_bytes"] <= row["slice_bytes"]
    before, after = rows[0], rows[-1]
    counts = {}
    for key in before["slice_events"]:
        values = [r["slice_events"][key] for r in rows]
        assert values == sorted(values)
        counts[key] = values[-1] - values[0]
    return dict(
        samples=len(rows),
        covers_game=before["host_ns"] <= first <= last <= after["host_ns"],
        peak_worker_bytes=max(r["current_bytes"] for r in rows),
        peak_slice_bytes=max(r["slice_bytes"] for r in rows),
        worker_oom_kills=max(r["oom_kill"] for r in rows),
        slice_events=counts,
    )


def interrupted_run(folder, actual, mib, bounds):
    import polars as pl

    stop = read(folder / "operator-stop.json")
    assert stop["unit"] == actual["group"].split("/")[-1]
    during = read(folder / "desktop-health-during-game.json")
    after = read(folder / "desktop-health-after-stop.json")
    assert during["utc"] < stop["utc"] < after["utc"]
    assert not during["guest_ssh_banner"] and after["guest_ssh_banner"]
    assert during["error"] == "TimeoutError"
    assert set(after["services"].values()) == {"active"}
    recovery = read(folder / "recovery.json")
    assert (
        recovery["source_unchanged_after_recovery"] and recovery["fsck_copy_exit"] == 1
    )
    saves = {}
    for name in ("save-competition", "save-dataset"):
        file = folder / "partial-saves" / (name + ".parquet")
        assert (
            sha256(file.read_bytes()).hexdigest()
            == recovery["save_file_sha256"][file.name]
        )
        saves[name] = pl.read_parquet(file).to_dicts()
        assert saves[name] == [{"game_id": "placeholder", "score": 0.0}]
    assert recovery["recovered_files"]["gateway"] == {"process.log": 0}
    live = (folder / "memory-long-live.log").read_text()
    assert (
        "[GGA] Game 1/1: cavebots " in live
        and "[GGA Gateway] Evaluation complete" not in live
    )
    rows = lines(folder / "devices.jsonl.gz")
    trace = disk.measure_trace(rows, actual["devices"])
    assert not trace["game_end_seen"] and rows[-1]["worker_exit"] is None
    assert (
        not (folder / "memory-long.tar.xz").exists()
        and not (folder / "worker-exit.txt").exists()
    )
    assert bounds["device_observer_exit"] != 0 and bounds["memory_observer_exit"] != 0
    first = next(r["host_ns"] for r in rows if r["game_started"])
    memory = host_memory(
        lines(folder / "unit-memory.jsonl.gz"), first, rows[-1]["host_ns"]
    )
    memory["covers_sampled_interval"] = memory.pop("covers_game")
    return dict(
        qualified=False,
        status="operator stopped after live desktop connection timeouts",
        memory_mib=mib,
        game=None,
        final_game_seconds=None,
        final_applied_replies=None,
        recovered_saves=saves,
        timing=bounds,
        partial_device_trace=trace,
        host_memory=memory,
        desktop_probe_seconds=dict(
            timeout=during["elapsed_seconds"], recovered=after["elapsed_seconds"]
        ),
    )


def verify(folder, mib):
    actual = machine(folder, mib)
    interrupted = (folder / "operator-stop.json").is_file()
    bounds = terminal(folder, actual, interrupted)
    if interrupted:
        return interrupted_run(folder, actual, mib, bounds)
    result = raster.trial(
        folder,
        "memory-long",
        actual["input_files"]["rehearse.py"],
        minutes=10,
        min_replies=2970,
    )
    game = result["game"]
    assert result["notebook"] == actual["input_files"]["entry.ipynb"]
    assert result["cpus"] == 4 and "llvmpipe" in result["renderer"]
    assert result["raster"]["widths"] == [4] and result["raster"]["setting_observed"]
    assert 0.85 * mib < result["guest"]["memory_total_kib"] / 1024 <= mib
    rows = lines(folder / "devices.jsonl.gz")
    trace = disk.measure_trace(rows, actual["devices"])
    begin = next(row["host_ns"] for row in rows if row["game_started"])
    end = next(
        (row["host_ns"] for row in rows if row["evaluation_complete"]),
        rows[-1]["host_ns"],
    )
    memory = host_memory(lines(folder / "unit-memory.jsonl.gz"), begin, end)
    assert rows[-1]["relaunches"] == result["restarts"]
    if rows[-1]["worker_exit"] is not None:
        assert int(rows[-1]["worker_exit"]) == bounds["worker_exit"]
    complete_trace = trace["game_end_seen"] or rows[-1]["worker_exit"] is not None
    observers_clean = bounds["device_observer_exit"] == bounds[
        "memory_observer_exit"
    ] == 0 and not any(bounds["observer_log_bytes"].values())
    qualified = bool(
        result["clean"]
        and game["elapsed_s"] == 600
        and game["replies"] >= 2970
        and complete_trace
        and observers_clean
        and bounds["worker_exit"] == 0
        and memory["covers_game"]
        and not memory["worker_oom_kills"]
        and not memory["slice_events"]["oom_kill"]
    )
    return dict(
        qualified=qualified,
        memory_mib=mib,
        game=result,
        timing=bounds,
        device_trace=trace,
        host_memory=memory,
    )


def compare(folder):
    small, large = [verify(folder / str(m), m) for m in (1536, 2560)]
    if small["game"] and large["game"]:
        for key in ("notebook", "seed", "renderer", "browser", "cpus", "modes"):
            assert small["game"][key] == large["game"][key], key
    a, b = small["timing"], large["timing"]
    assert (
        a["host_boot_id"] == b["host_boot_id"]
        and a["guest_boot_id"] != b["guest_boot_id"]
    )
    assert a["stop_us"] < b["start_us"]
    choice = next((r["memory_mib"] for r in (small, large) if r["qualified"]), None)
    return dict(qualified_memory_mib=choice, control=small, trial=large)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, default=HERE)
    parser.add_argument("--memory-mib", type=int, choices=(1536, 2560))
    args = parser.parse_args()
    value = (
        verify(args.folder / str(args.memory_mib), args.memory_mib)
        if args.memory_mib
        else compare(args.folder)
    )
    print(json.dumps(value, indent=2))
