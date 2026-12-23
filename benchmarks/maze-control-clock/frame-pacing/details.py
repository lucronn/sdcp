"""Read timing distributions and the first actual picture difference from original runs."""
from argparse import ArgumentParser
import gzip
import json
from pathlib import Path
from statistics import median, quantiles

import numpy as np
from PIL import Image

from measure import GAMES, read


def intervals(folder, game):
    path, = (folder / "render-timings" / game).glob("attempt-*.jsonl.gz")
    with gzip.open(path, "rt") as stream:
        frames = [r for r in map(json.loads, stream)
                  if r["completed"] and r["after"] == r["before"] + 1 and r["before"] >= 0]
    summary = {}
    def distribution(values):
        return {"median_ms": round(median(values), 3),
                "p95_ms": round(quantiles(values, n=100, method="inclusive")[94], 3)
                if len(values) > 1 else None}
    for field in ("tick", "picture"):
        times = []
        for row in frames:
            spans = row[field]
            if not all(row["start_ns"] <= a <= b <= row["end_ns"] for a,b in spans):
                raise ValueError("Nested browser interval outside its frame")
            times.append(sum(b-a for a,b in spans) / 1e6)
        if times:
            summary[field] = {**distribution(times),
                              "total_s": round(sum(times) / 1000, 4)}
    by_frame = {r["after"]: r for r in frames}
    if len(by_frame) != len(frames):
        raise ValueError("Repeated frame numbers make the clock join ambiguous")
    after_picture, after_next, relay = [], [], []
    for turn in read(folder / "turns.json"):
        f = turn["frame"]
        if f not in by_frame:
            continue
        request = turn["request_ns"]
        if request < by_frame[f]["end_ns"]:
            raise ValueError("A decision request precedes its pictured frame")
        after_picture.append((request - by_frame[f]["end_ns"]) / 1e6)
        relay.append((turn["reply_ns"] - request) / 1e6)
        if f + 1 in by_frame:
            after_next.append((request - by_frame[f + 1]["end_ns"]) / 1e6)
    if after_picture:
        summary["picture_to_request"] = {"count": len(after_picture), **distribution(after_picture)}
        summary["request_to_reply"] = distribution(relay)
    if after_next:
        summary["next_picture_to_request"] = {"count": len(after_next),
            "next_picture_already_finished": sum(ms >= 0 for ms in after_next), **distribution(after_next)}
    return summary


def compare_pictures(folder, game, order):
    streams = [read(folder / f"{game}-{role}-{order}" / "turns.json") for role in ("stock", "trial")]
    # Use the frame numbers actually published, including incomplete games.
    looks = [{round(t * 20): key for r in rows for t,key in r["recent"]} for rows in streams]
    shared = sorted(looks[0].keys() & looks[1].keys())
    changed = [i for i in shared if looks[0][i] != looks[1][i]]
    replies = [{r["frame"]: r["previous"] for r in rows if r["previous"] and
                r["previous"].get("ok") and "frame" in r["previous"]} for rows in streams]
    ack_frames = replies[0].keys() & replies[1].keys()
    differences = {field: sum(replies[0][f][field] != replies[1][f][field] for f in ack_frames)
                   for field in ("frame", "received_frame", "run_frame")}
    first = None
    if changed:
        f = changed[0]
        keys = [stream[f] for stream in looks]
        paths = [folder / "pictures" / (key + ".jpg") for key in keys]
        with Image.open(paths[0]) as left, Image.open(paths[1]) as right:
            a, b = (np.asarray(im.convert("RGB"), dtype=np.int16) for im in (left, right))
        if a.shape != b.shape:
            raise ValueError("Camera geometry differs")
        error = np.max(np.abs(a - b), axis=2)
        first = {"frame": f, "seconds": f / 20, "pictures": keys,
                 "pixels": int(error.size), "rgb_changed": int(np.count_nonzero(error)),
                 "pixels_with_channel_difference_at_least_16": int(np.count_nonzero(error >= 16))}
    return {"shared_camera_frames": len(shared), "jpeg_differences": len(changed), "first_difference": first,
            "shared_acknowledgments": len(ack_frames), "different_effect_frame": differences["frame"],
            "different_counted_receipt_frame": differences["received_frame"],
            "different_browser_frame_at_receipt": differences["run_frame"]}


def details(folder):
    report = read(folder / "results.json")
    result = {}
    for game, orders in report["games"].items():
        assert game in GAMES
        result[game] = {}
        for order, pair in orders.items():
            same = compare_pictures(folder, game, order)
            assert same["shared_camera_frames"] - same["jpeg_differences"] == pair["matched"]["camera_frames"]
            timing = {role: intervals(folder / f"{game}-{role}-{order}", game) for role in ("stock","trial")}
            for role, fields in timing.items():
                frame = pair["arms"][role]["frame_timing"]
                assert fields["tick"]["total_s"] == frame["game_tick_s"]
                assert fields["picture"]["total_s"] == frame["wait_for_picture_s"]
            result[game][order] = {"camera": same, "frame_timing": timing}
    return result


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("originals", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps(details(args.originals), indent=2) + "\n")
