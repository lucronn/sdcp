"""Align external guest CPU counters with the stock organizer's game windows."""

from collections import Counter, defaultdict
from datetime import datetime
import json
from pathlib import Path
import re
from statistics import median


FINISHED = re.compile(r"^\[GGA\]\[([\w-]+)\] Finished in ([0-9.]+)s$", re.MULTILINE)
REQUIRED_ROLES = {"participant", "renderer", "gpu_process"}


def cpu_by_game(folder, games, host_samples):
    rows = [json.loads(line) for line in (folder / "cpu-samples.jsonl").read_bytes().splitlines()]
    header, *samples, terminal = rows
    assert header["schema"] == 1 and header["period_s"] == 3 and header["available_cpus"] == 6
    assert terminal["exit_code"] == 0
    assert all(a["t"] < b["t"] for a, b in zip(samples, samples[1:]))
    log = (folder / "proof-full/gateway/process.log").read_text()
    wall = defaultdict(list)
    for name, seconds in FINISHED.findall(log):
        wall[name].append(float(seconds))
    start = datetime.fromisoformat(header["utc"]).timestamp()
    loads = [(datetime.fromisoformat(row["utc"]).timestamp() - start, row["host_load_1m"])
             for row in host_samples if "host_load_1m" in row]
    result = {}
    for name in games:
        row = game_window(samples, wall[name], name, header["ticks_per_s"])
        if "first_observed_s" in row:
            values = [load for t, load in loads if row["first_observed_s"] <= t <= row["last_observed_s"]]
            if values:
                row["host_load_1m"] = dict(samples=len(values), minimum=round(min(values), 2),
                                           median=round(median(values), 2), maximum=round(max(values), 2))
        result[name] = row
    cpu_seconds = [row["observer_cpu_s"] for row in samples if "observer_cpu_s" in row]
    observer = dict(samples=len(samples), sample_errors=sum("sample_error" in row for row in samples),
                    period_s=header["period_s"], wall_s=terminal["t"],
                    process_cpu_s=round(cpu_seconds[-1] - cpu_seconds[0], 3) if cpu_seconds else None)
    return result, observer


def game_window(samples, logged_times, name, hz):
    indices = [i for i, sample in enumerate(samples) if sample.get("game") == name]
    problems = []
    if len(logged_times) != 1:
        problems.append("expected one organizer finish time")
    if not indices:
        return {"problems": [*problems, "no samples in the game window"], "qualified": False}

    first, last = indices[0], indices[-1]
    if first == 0 or last == len(samples) - 1:
        problems.append("missing a boundary observation")
    window = samples[max(0, first-1):last+2]
    if len(window) < 2:
        return {"problems": [*problems, "no sample intervals"], "qualified": False}
    pairs = list(zip(window, window[1:]))
    max_gap = max(b["t"] - a["t"] for a, b in pairs)
    if max_gap > 10:
        problems.append("sampling gap above 10 seconds")

    ticks, pressure_us, sightings = Counter(), Counter(), Counter()
    guest = [0] * 8
    covered = observer_cpu = 0.0
    pressure_seconds = Counter()
    for i in indices:
        sightings.update(role for role, count in samples[i]["roles"].items() if count > 0)
    for a, b in pairs:
        if a.get("game") != name or b.get("game") != name:
            continue
        dt = b["t"] - a["t"]
        if dt > 10:
            continue
        covered += dt
        assert all(value >= 0 for value in b["process_ticks"].values())
        ticks.update(b["process_ticks"])
        for i, (before, after) in enumerate(zip(a["cpu_ticks"], b["cpu_ticks"], strict=True)):
            guest[i] += after - before
        observer_cpu += b["observer_cpu_s"] - a["observer_cpu_s"]
        for key in a["pressure_some_us"].keys() & b["pressure_some_us"].keys():
            pressure_us[key] += b["pressure_some_us"][key] - a["pressure_some_us"][key]
            pressure_seconds[key] += dt

    wall_s = sum(logged_times)
    coverage = covered / wall_s if wall_s else 0.0
    if not 0.95 <= coverage <= 1.05:
        problems.append("sampled wall time does not match the organizer within 5%")
    missing = REQUIRED_ROLES - sightings.keys()
    if missing:
        problems.append("process never observed: " + ", ".join(sorted(missing)))
    metrics = dict(samples=len(indices), role_sightings=dict(sightings), logged_wall_s=wall_s,
                   first_observed_s=samples[first]["t"], last_observed_s=samples[last]["t"],
                   sampled_wall_s=round(covered, 3), coverage_pct=round(100 * coverage, 2),
                   largest_gap_s=round(max_gap, 3), observer_cpu_s=round(observer_cpu, 3),
                   min_available_mib=round(min(samples[i]["memory_available_kib"] for i in indices)/1024, 1),
                   qualified=not problems, problems=problems)
    if covered:
        busy = sum(guest[i] for i in (0, 1, 2, 5, 6))
        metrics.update(
            process_mean_cores={key:round(ticks[key]/hz/covered, 4) for key in sorted(sightings.keys() | ticks.keys())},
            guest_busy_cores=round(busy/hz/covered, 4),
            guest_steal_s=round(guest[7]/hz, 2), guest_iowait_s=round(guest[4]/hz, 2),
            pressure_some_pct={key:round(100 * value / 1e6 / pressure_seconds[key], 3)
                               for key, value in pressure_us.items()},
        )
    return metrics
