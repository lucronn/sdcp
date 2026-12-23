"""Reconcile the extra screencast clocks with the organizer's frame intervals and controls."""
from argparse import ArgumentParser
import gzip
import json
from pathlib import Path
from statistics import median, quantiles
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from measure import GAMES, arm, common_options, count_route_matches, launch_command, read


def rows(path):
    with gzip.open(path, "rt") as stream:
        return list(map(json.loads, stream))


def distribution(ns):
    if not ns:
        return None
    values = [n / 1e6 for n in ns]
    return {"median_ms": round(median(values), 3),
            "p95_ms": round(quantiles(values, n=100, method="inclusive")[94], 3) if len(values) > 1 else None,
            "total_s": round(sum(values) / 1000, 4)}


def intervals(folder, game):
    events = rows(folder / "screencast-events.jsonl.gz")
    trace, = (folder / "render-timings" / game).glob("attempt-*.jsonl.gz")
    original = [r for r in rows(trace) if r["completed"] and r["after"] == r["before"] + 1]
    if [r["after"] for r in original] != [e["frame"] for e in events]:
        raise ValueError("Organizer frames do not match the callback trace")
    before, after, wake, offsets, missing = [], [], [], [], []
    already_arrived = 0
    for event, record in zip(events, original, strict=True):
        (left, right), = record["picture"]
        start, end = event["wait_start_ns"], event["wait_end_ns"]
        if not left <= start <= end <= right:
            raise ValueError("Callback clock falls outside the organizer's own wait")
        offsets.extend([event["wait_start_epoch_ns"] - start, event["wait_end_epoch_ns"] - end])
        if len(event["stamps_us"]) != 1 or len(event["arrivals"]) != 1:
            missing.append(event["frame"])
            continue
        stamp = event["stamps_us"][0] * 1000
        update = round(event["tick_epoch_ms"] * 1e6)
        epoch, arrived = event["arrivals"][0]
        if stamp < update or arrived > end:
            raise ValueError("A matched JPEG precedes its game frame or follows the return of its bytes")
        offsets.append(epoch - arrived)
        before.append(stamp - update)
        after.append(epoch - stamp)
        wake.append(end - arrived)
        already_arrived += arrived < start
    return {"frames": len(events), "matched": len(before), "unmatched_frames": missing,
            "event_before_wait": already_arrived,
            "negative_stamp_to_arrival": sum(n < 0 for n in after),
            "wall_minus_monotonic_range_ms": round((max(offsets) - min(offsets)) / 1e6, 3) if offsets else None,
            "update_to_chrome_stamp": distribution(before),
            "chrome_stamp_to_python": distribution(after),
            "python_to_wait_return": distribution(wake)}


def report(probe, control, stage):
    pins = read(HERE / "inputs.json")
    sys.path.insert(0, str(stage / "source"))
    result = {}
    for game, score_reader in GAMES.items():
        cases = [(probe / game, probe), (control / f"{game}-stock-A", control)]
        arms, turns, launches = [], [], []
        for folder, root in cases:
            summary, stream, info = arm(folder, root / "pictures", set(), 30, pins,
                                        game_id=game, score_reader=score_reader)
            if info["salt"] is not None or info["date"] != "2026-07-23" or info["role"] != "live":
                raise ValueError("Different practice seed, date or participant role")
            launch = read(folder / "launch.json")
            if [launch["executable"], *launch["options"]] != launch_command(root / (folder.name + ".log")):
                raise ValueError("Launch differs from native browser log")
            launches.append(launch)
            arms.append(summary)
            turns.append(stream)
        observation, baseline = arms
        if launches[0]["sha256"] != launches[1]["sha256"]:
            raise ValueError("Different Chromium binary")
        # Keep every switch, including either trial setting. Only the temporary profile path varies.
        options_match = common_options(launches[0], None) == common_options(launches[1], None)
        receipts = [{r["frame"]: r["previous"]["frame"] for r in stream
                     if (r["previous"] or {}).get("ok") and "frame" in r["previous"]} for stream in turns]
        shared = receipts[0].keys() & receipts[1].keys()
        result[game] = {"clock": intervals(probe / game, game), "probe": observation, "standard": baseline,
                        "matched": count_route_matches(*turns), "same_options": options_match,
                        "same_renderer": bool(observation["renderer"]) and not observation["renderer"].startswith("unknown")
                                         and observation["renderer"] == baseline["renderer"],
                        "same_seed": observation["seed"] == baseline["seed"],
                        "same_pictured_score": bool(observation["pictured_peak"])
                                              and observation["pictured_peak"] == baseline["pictured_peak"],
                        "shared_receipts": len(shared),
                        "different_effect_frames": sum(receipts[0][k] != receipts[1][k] for k in shared)}
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("probe", "control", "stage", "output"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    out = report(args.probe.resolve(), args.control.resolve(), args.stage.resolve())
    args.output.write_text(json.dumps(out, indent=2) + "\n")
