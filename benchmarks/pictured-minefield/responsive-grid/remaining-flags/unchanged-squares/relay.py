"""Compare live request times only at matching game frames, pictures and actions."""
from argparse import ArgumentParser
from math import ceil, isfinite
import json
from pathlib import Path
from statistics import median
import tarfile


def native_turns(camera):
    with tarfile.open(camera) as log:
        turns = [json.loads(row) for row in log.extractfile("turns.jsonl")]
        pictures = json.load(log.extractfile("pictures.json"))
    data = {}
    previous_image = None
    for turn, pic in zip(turns, pictures, strict=True):
        assert turn["frame"] == pic["frame"] and turn["image_sha256"] == pic["image"]
        receipt = turn["previous"]
        # The preceding reply has a wall-latency measurement of its own.
        if isinstance(receipt, dict):
            receipt = {key: value for key, value in receipt.items() if key != "wall_latency_s"}
        same_input_and_action = (pic, receipt, turn["tool"], turn["params"], previous_image)
        latency = turn["relay_ms"]
        assert isfinite(latency) and latency >= 0 and pic["frame"] not in data
        group = "first_picture" if previous_image is None else (
            "repeated_picture" if pic["image"] == previous_image else "changed_picture")
        data[pic["frame"]] = (same_input_and_action, group, latency)
        previous_image = pic["image"]
    return data


def distribution(values):
    ordered = sorted(values)
    return {"median_ms": median(ordered), "p95_ms": ordered[ceil(.95*len(ordered))-1], "max_ms": ordered[-1]}


def compare(case):
    readers = [native_turns(case / role / "game.tar.gz") for role in ("release", "trial")]
    matching = []
    for frame in sorted(readers[0].keys() & readers[1].keys()):
        left, right = (data[frame] for data in readers)
        if left[:2] == right[:2]:
            matching.append({"frame": frame, "group": left[1], "previous_ms": left[2], "candidate_ms": right[2]})
    groups = {}
    for key in ("first_picture", "repeated_picture", "changed_picture"):
        rows = [r for r in matching if r["group"] == key]
        if rows:
            groups[key] = {"pairs": len(rows),
                           "previous": distribution([r["previous_ms"] for r in rows]),
                           "candidate": distribution([r["candidate_ms"] for r in rows]),
                           "median_paired_saving_ms": median(r["previous_ms"]-r["candidate_ms"] for r in rows)}
    return {"received": [len(r) for r in readers], "comparable": len(matching),
            "matched_groups": groups, "pairs": matching}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("case", type=Path)
    args = cli.parse_args()
    print(json.dumps(compare(args.case), indent=2))
