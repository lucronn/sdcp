"""Reconcile a stock attempt with host observations of its virtual disks."""

import argparse
from bisect import bisect_left
import gzip
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from check_trials import source_identity, trial
from check_long import relaunches
if __package__:
    from .prepare import launcher
else:
    from prepare import launcher

FIELDS = (
    "rd_bytes",
    "wr_bytes",
    "rd_operations",
    "wr_operations",
    "rd_total_time_ns",
    "wr_total_time_ns",
)


def window(start, end, devices):
    per_disk = {}
    for device, identity in devices.items():
        a, b = start["devices"][device], end["devices"][device]
        delta = {k: b[k] - a[k] for k in FIELDS}
        per_disk[identity["file"]] = dict(
            read_bytes=delta["rd_bytes"],
            reads=delta["rd_operations"],
            read_request_s=round(delta["rd_total_time_ns"] / 1e9, 3),
            write_bytes=delta["wr_bytes"],
            writes=delta["wr_operations"],
            write_request_s=round(delta["wr_total_time_ns"] / 1e9, 3),
        )
    total_reads = sum(r["read_bytes"] for r in per_disk.values())
    software = per_disk["runtime.sqfs"]["read_bytes"]
    return dict(
        sampled_s=round((end["host_ns"] - start["host_ns"]) / 1e9, 3),
        disks=per_disk,
        software_read_pct=round(100 * software / total_reads, 2)
        if total_reads
        else None,
        qemu_process_storage_read_bytes=end["host_process_read_bytes"]
        - start["host_process_read_bytes"],
    )


def measure_trace(rows, devices):
    if len(rows) < 2:
        raise ValueError("At least two host disk samples are required")
    if rows[0]["game_started"] or not any(r["game_started"] for r in rows):
        raise ValueError("Missing the beginning of the game")
    times = [r["host_ns"] for r in rows]
    for a, b in zip(rows, rows[1:]):
        assert a["host_ns"] < b["host_ns"]
        assert not a["game_started"] or b["game_started"]
        assert not a["evaluation_complete"] or b["evaluation_complete"]
        assert a["relaunches"] <= b["relaunches"]
        assert a["host_process_read_bytes"] <= b["host_process_read_bytes"]
        assert set(a["devices"]) == set(b["devices"]) == set(devices)
        for key in devices:
            assert all(a["devices"][key][k] <= b["devices"][key][k] for k in FIELDS)
    start = next(i for i, r in enumerate(rows) if r["game_started"])
    finish = next((i for i, r in enumerate(rows) if r["evaluation_complete"]), None)
    end = finish if finish is not None else len(rows) - 1
    restarts = []
    for i in range(start, end + 1):
        if rows[i]["relaunches"] > (rows[i - 1]["relaunches"] if i else 0):
            first = bisect_left(times, times[i] - 60_000_000_000, lo=start, hi=i + 1)
            restarts.append(
                dict(
                    count=rows[i]["relaunches"], **window(rows[first], rows[i], devices)
                )
            )
    return dict(
        samples=len(rows),
        game_end_seen=finish is not None,
        elapsed_at_first_sample_ns=times[0],
        elapsed_at_last_sample_ns=times[-1],
        max_sample_gap_s=round(max(b - a for a, b in zip(times, times[1:])) / 1e9, 3),
        game=window(rows[start], rows[end], devices),
        relaunch_windows=restarts,
    )


def identity(folder, mode):
    machine = json.loads((folder / f"{mode}-machine.json").read_text())
    original = json.loads((HERE.parent / "solo-machine.json").read_text())
    for key in (
        "input_files",
        "qemu",
        "gates",
        "soft_limit",
        "hard_limit",
        "software_bytes",
    ):
        assert machine[key] == original[key]
    assert machine["shared_software_file"] and machine["qemu_has_software_open"]
    assert machine["group"].endswith(f"/sdcp-contest-io-{mode}-20261220.service")
    options = launcher((HERE.parents[1] / "launch.sh").read_text(), mode)
    assert machine["launcher_sha256"] == sha256(options.encode()).hexdigest()
    devs = machine["devices"]
    assert {d["file"] for d in devs.values()} == {
        "OVMF_CODE_4M.fd",
        "firmware-vars.fd",
        "boot.qcow2",
        "seed.img",
        "runtime.sqfs",
        "work.img",
    }
    assert devs["software"] == {
        "file": "runtime.sqfs",
        "read_only": True,
        "cache_direct": mode == "direct",
    }
    # These captures came from x86-64 Linux. O_DIRECT is octal 040000 on that platform.
    flags = machine["software_descriptor_flags"]
    assert flags and all(
        f & 3 == 0 and bool(f & 0o40000) == (mode == "direct") for f in flags
    )
    return devs


def cache_residency(path, first_game, game_end):
    with gzip.open(path, "rt") as stream:
        rows = [
            r for r in map(json.loads, stream) if first_game <= r["host_ns"] <= game_end
        ]
    assert len(rows) >= 2 and all(
        a["host_ns"] < b["host_ns"] for a, b in zip(rows, rows[1:])
    )
    first, last = rows[0], rows[-1]
    assert first["host_ns"] > first_game
    for r in rows:
        assert (
            r["software_bytes"] == first["software_bytes"]
            and r["page_bytes"] == first["page_bytes"]
        )
        assert (
            r["total_pages"]
            == (r["software_bytes"] + r["page_bytes"] - 1) // r["page_bytes"]
        )
        assert 0 <= r["resident_pages"] <= r["total_pages"]
    percentages = [100 * r["resident_pages"] / r["total_pages"] for r in rows]
    return dict(
        samples=len(rows),
        first_game_minute=round((first["host_ns"] - first_game) / 60e9, 2),
        last_game_minute=round((last["host_ns"] - first_game) / 60e9, 2),
        min_resident_pct=round(min(percentages), 2),
        median_resident_pct=round(median(percentages), 2),
        max_resident_pct=round(max(percentages), 2),
        unit_file_refaults_in_window=last["unit_refault_file"]
        - first["unit_refault_file"],
    )


def check_mode(folder, mode):
    devices = identity(folder, mode)
    with gzip.open(folder / (mode + "-devices.jsonl.gz"), "rt") as stream:
        rows = [json.loads(line) for line in stream]
    trace = measure_trace(rows, devices)
    guest_events, departed, _ = relaunches(folder / (mode + "-stock.tar.xz"))
    trace["guest_relaunch_windows"] = guest_events
    trace["departed_guest_process_reads"] = departed
    with (
        TemporaryDirectory() as output,
        tarfile.open(folder / (mode + "-stock.tar.xz")) as tape,
    ):
        assert all(m.isfile() or m.isdir() for m in tape.getmembers())
        tape.extractall(output, filter="data")
        # The unchanged ten-minute schedule calls its trial memory-long on both workers.
        game = trial(Path(output), "memory-long", 10.0, 2970)
    receipt = json.loads((folder / (mode + "-exit.json")).read_text())
    assert (
        receipt["worker_exit"] == 0
        and receipt["qemu_success"]
        and receipt["desktop_active"]
    )
    for name, digest in receipt["collector_files"].items():
        source = (HERE.parent if name == "capture_machine.py" else HERE) / name
        assert sha256(source.read_bytes()).hexdigest() == digest
    with gzip.open(folder / (mode + "-unit-memory.jsonl.gz"), "rt") as stream:
        memory = [json.loads(line) for line in stream]
    first_game = next(row["host_ns"] for row in rows if row["game_started"])
    assert len(memory) > 1 and all(
        a["host_ns"] < b["host_ns"] for a, b in zip(memory, memory[1:])
    )
    game_end = next(
        (r["host_ns"] for r in rows if r["evaluation_complete"]), rows[-1]["host_ns"]
    )
    memory_complete = (
        memory[0]["host_ns"] < first_game and memory[-1]["host_ns"] >= game_end
    )
    if mode == "cached":
        trace["software_page_residency"] = cache_residency(
            folder / "cached-cache-pages.jsonl.gz", first_game, game_end
        )
    host_oom = max(row["oom_kill"] for row in memory)
    trace["host_unit_memory"] = dict(
        samples=len(memory),
        covers_game=memory_complete,
        peak_bytes=max(row["current_bytes"] for row in memory),
        oom_kills=host_oom,
    )
    assert rows[-1]["relaunches"] == game["browser_relaunches"]
    assert (guest_events[-1]["log_count"] if guest_events else 0) == game[
        "browser_relaunches"
    ]
    if rows[-1]["worker_exit"] is not None:
        assert int(rows[-1]["worker_exit"]) == receipt["worker_exit"]
    qualified = (
        game["clean"]
        and game["seconds"] == 600
        and game["applied"] * 100 >= 99 * game["scheduled"]
        and game["guest"]["kernel_oom_kills"] == 0
        and not game["sampler_error"]
        and game["guest"]["sampled_evaluation_end"]
        and trace["game_end_seen"]
        and receipt["observer_success"]
        and memory_complete
        and host_oom == 0
    )
    return dict(game=game, trace=trace, qualifies=qualified, terminal=receipt)


def check(folder):
    source_identity(solo=True)
    results = {mode: check_mode(folder, mode) for mode in ("direct", "cached")}
    direct, cached = (results[m] for m in ("direct", "cached"))
    assert (
        direct["trace"]["elapsed_at_last_sample_ns"]
        < cached["trace"]["elapsed_at_first_sample_ns"]
    )
    assert direct["terminal"]["host_boot_id"] == cached["terminal"]["host_boot_id"]
    for key in ("notebook", "seed", "browser", "cpus", "renderer"):
        assert direct["game"][key] == cached["game"][key]
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, default=HERE, nargs="?")
    print(json.dumps(check(parser.parse_args().folder), indent=2))
