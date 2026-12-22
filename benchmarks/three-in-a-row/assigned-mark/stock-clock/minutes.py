"""Summarize complete stock game minutes from the existing external Linux observer."""
import argparse
from hashlib import file_digest
import json
from math import floor
from pathlib import Path
import tarfile


def minute_windows(rows, game):
    header, *samples, finished = rows
    if header["schema"] != 1 or header["period_s"] != 3 or finished.get("exit_code") != 0:
        raise ValueError("Expected a finished three-second stock observer trace")
    hz = header["ticks_per_s"]
    sightings = [row["t"] for row in samples if row.get("game") == game]
    if not sightings:
        raise ValueError(f"No external observations for {game}")
    start = sightings[0]
    last = sightings[-1] - start
    buckets = {}
    for left, right in zip(samples, samples[1:]):
        if left.get("game") != game or right.get("game") != game:
            continue
        elapsed = right["t"] - left["t"]
        if elapsed <= 0:
            raise ValueError("Time did not advance")
        # Assign the whole measured interval to its midpoint's wall-clock minute.
        # This preserves integer CPU ticks without interpolating between readings.
        minute = floor(((left["t"] + right["t"]) / 2 - start) / 60)
        slot = buckets.setdefault(minute, dict(elapsed=0., paired=0., gpu=0, entrant=0,
                                               pressure=0, longest_gap=0., missed=0))
        slot["longest_gap"] = max(slot["longest_gap"], elapsed)
        if elapsed > 10:
            slot["missed"] += 1
            continue
        pressure = right["pressure_some_us"]["cpu"] - left["pressure_some_us"]["cpu"]
        if pressure < 0:
            raise ValueError("CPU pressure counter went backwards")
        slot["elapsed"] += elapsed
        slot["pressure"] += pressure
        roles = ("gpu_process", "participant")
        if all(left["roles"].get(r, 0) and right["roles"].get(r, 0) for r in roles):
            slot["paired"] += elapsed
            slot["gpu"] += right["process_ticks"].get("gpu_process", 0)
            slot["entrant"] += right["process_ticks"].get("participant", 0)
    output = []
    for minute, slot in sorted(buckets.items()):
        seconds = slot["elapsed"]
        paired = slot["paired"]
        # The final minute may be partial even when its measured span is near 60 s.
        complete = ((minute + 1) * 60 <= last and slot["missed"] == 0
                    and seconds >= 57 and paired >= 0.95 * seconds)
        output.append(dict(minute=minute + 1, complete=complete,
                           covered_s=round(seconds, 3), paired_role_s=round(paired, 3),
                           largest_gap_s=round(slot["longest_gap"], 3),
                           missing_intervals=slot["missed"],
                           graphics_core_s_per_s=round(slot["gpu"] / hz / paired, 4) if paired else None,
                           entrant_core_s_per_s=round(slot["entrant"] / hz / paired, 4) if paired else None,
                           guest_cpu_pressure_pct=round(100 * slot["pressure"] / 1e6 / seconds, 3)
                           if seconds else None))
    return output


def measurements(study):
    archive = study / "linux-originals.tar.gz"
    expected = json.loads((study / "finished.json").read_bytes())
    with archive.open("rb") as source:
        if expected["exit_code"] != 0 or file_digest(source, "sha256").hexdigest() != expected["archive"]:
            raise ValueError("Stock guest archive failed its exit or checksum check")
    with tarfile.open(archive, "r:gz") as bundle:
        with bundle.extractfile("cpu-samples.jsonl") as trace:
            rows = [json.loads(line) for line in trace]

    return {game: minute_windows(rows, game) for game in ("blarglike", "asteroid_capitalist")}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("study", type=Path, help="Directory containing finished.json and linux-originals.tar.gz")
    args = cli.parse_args()
    print(json.dumps(measurements(args.study), indent=2, allow_nan=False))
