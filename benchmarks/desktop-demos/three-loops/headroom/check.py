"""Recompute the four game rendering and CPU results from the guest's measurements."""

import gzip
import hashlib
import json
from math import ceil
from pathlib import Path

HERE = Path(__file__).resolve().parent
INTERVAL_NS = 1_000_000_000
TICK_NS = 8_000_000
CONDITIONS = ("idle", "perception", "timer", "both")


def count_changes(data):
    # A heartbeat may report the same output buffer several times.
    # Carry the last pre-roll digest into the first one-second interval.
    start, stop = data["start_ns"], data["stop_ns"]
    assert stop - start == 60 * INTERVAL_NS
    bins = [0] * 60
    observed = gaps = repeats = invalid = 0
    previous = None
    last_check = 0
    for serial, painted, checked, digest in data["samples"]:
        assert checked > last_check
        last_check = checked
        if digest is None:
            invalid += start <= checked < stop
            continue
        assert (
            serial > 0 and 0 < painted <= checked and len(bytes.fromhex(digest)) == 32
        )
        if previous is None:
            assert painted < start
        else:
            old_serial, old_time, old_digest = previous
            if serial == old_serial:
                assert (painted, digest) == (old_time, old_digest)
                repeats += start <= painted < stop
                continue
            assert serial > old_serial and painted >= old_time
            if start <= painted < stop:
                observed += 1
                gaps += serial - old_serial - 1
                # A gap can establish at most one observed difference.
                if digest != old_digest:
                    bins[(painted - start) // INTERVAL_NS] += 1
        previous = serial, painted, digest
    assert last_check >= stop and observed > 1
    return {
        "observed_fronts": observed,
        "skipped_fronts": gaps,
        "patch_changes": sum(bins),
        "changes_per_second": bins,
        "distinct_fps_lower_bound": round(sum(bins) / 60, 3),
        "held_front_rechecks": repeats,
        "invalid": invalid,
    }


def cpu_use(samples):
    assert len(samples) == 61
    first, last = samples[0], samples[-1]
    elapsed = last["at_ns"] - first["at_ns"]
    assert abs(elapsed - 60 * INTERVAL_NS) < INTERVAL_NS / 4
    assert set(first["cpu"]) == {"cpu0", "cpu1", "cpu2", "cpu3"}
    cpus = {}
    for name, initial in first["cpu"].items():
        final = last["cpu"][name]
        assert len(initial) == len(final) == 8
        # Linux /proc/stat. Guest ticks are already included in user and nice.
        user, nice, system, idle, wait, irq, softirq, steal = [
            b - a for a, b in zip(initial, final)
        ]
        active = user + nice + system + irq + softirq
        total = active + idle + wait + steal
        cpus[name] = {
            "busy_percent": round(100 * active / total, 2),
            "steal_percent": round(100 * steal / total, 2),
            "io_wait_percent": round(100 * wait / total, 2),
        }
    return {
        "cpu": cpus,
        "observer_percent_of_one_cpu": round(
            100 * (last["reader_cpu_ns"] - first["reader_cpu_ns"]) / elapsed, 2
        ),
        "min_available_mib": min(r["available_kib"] for r in samples) // 1024,
    }


def timer_stats(ticks, start, stop):
    assert [planned for planned, _ in ticks] == list(range(start, stop, TICK_NS))
    lateness = sorted(actual - planned for planned, actual in ticks)
    assert lateness[0] >= 0
    return {
        "scheduled": len(ticks),
        "delivered_by_end": sum(actual < stop for _, actual in ticks),
        "p99_wake_lateness_ms": round(lateness[ceil(len(ticks) * 0.99) - 1] / 1e6, 3),
        "full_period_late": sum(ns >= TICK_NS for ns in lateness),
    }


def summarize(condition, run):
    data = run["samples"]
    assert data["complete"] and data["case"] == condition
    assert data["resolution"] == [1280, 720] and data["surface"] == [0, 0, 1280, 720]
    assert data["bounds"] == [422, 224, 128, 128]
    assert data["columns"] == ["front", "painted_ns", "checked_ns", "sha256"]
    before, after = data["before"], data["after"]
    for counter in ("acquires", "releases", "payload_bytes_written", "active_leases"):
        assert before[counter] == after[counter]
    assert (
        before["acquires"] == before["releases"] == 1 and before["active_leases"] == 0
    )
    assert before["payload_bytes_written"] == 128 * 128 * 4
    report = {**count_changes(data), **cpu_use(data["cpu"])}
    if condition in ("perception", "both"):
        work = run["perception"]
        assert work["affinity"] == [3]
        report["synthetic_percent_of_one_cpu"] = round(
            100 * work["cpu_ns"] / (60 * INTERVAL_NS), 2
        )
    if condition in ("timer", "both"):
        report["timer"] = timer_stats(
            run["timer"]["ticks"], data["start_ns"], data["stop_ns"]
        )
    return report


def replay():
    archive = (HERE / "samples.json.gz").read_bytes()
    runs = json.loads(gzip.decompress(archive))
    assert set(runs) == set(CONDITIONS)
    assert all(
        run["samples"]["command"] == runs["idle"]["samples"]["command"]
        for run in runs.values()
    )
    return {
        "samples_sha256": hashlib.sha256(archive).hexdigest(),
        "seconds_per_condition": 60,
        "resolution": [1280, 720],
        "patch": [422, 224, 128, 128],
        "additional_crop_payload_bytes_per_condition": 0,
        "conditions": {name: summarize(name, runs[name]) for name in CONDITIONS},
    }


if __name__ == "__main__":
    result = replay()
    assert result == json.loads((HERE / "result.json").read_bytes())
    for name, row in result["conditions"].items():
        print(name, row["distinct_fps_lower_bound"], "observed changes/s")
