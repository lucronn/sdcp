"""Measure a fixed 900-pixel camera opening in seven alternating pairs of new processes."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from statistics import median
from time import process_time_ns
from types import SimpleNamespace
import json
import platform
import subprocess
import sys
import tarfile


def observations(camera):
    with tarfile.open(camera) as archive:
        packets = json.load(archive.extractfile("pictures.json"))
        turns = [json.loads(line) for line in archive.extractfile("turns.jsonl")]
        for picture, turn in zip(packets, turns, strict=True):
            if picture["frame"] > 20:
                break
            assert picture["frame"] == turn["frame"]
            jpeg = archive.extractfile("pictures/" + picture["image"] + ".jpg").read()
            assert sha256(jpeg).hexdigest() == picture["image"]
            yield SimpleNamespace(frame=turn["frame"], image=jpeg, last_action=turn["previous"],
                                  info=picture["info"] or packets[0]["info"]), [turn["tool"], turn["params"]]


def single(source, camera):
    pictures = list(observations(camera))
    sys.path.insert(0, str(source.resolve()))
    before_import = process_time_ns()
    import agent
    from minefield import Minefield
    start = process_time_ns()
    player = Minefield()
    rows = []
    for obs, expected in pictures:
        result = list(player.decide(obs, agent.slide_number))
        finished = process_time_ns()
        assert result == expected, (obs.frame, result, expected)
        rows.append({"frame": obs.frame, "reply": result, "cumulative_ms": (finished - start) / 1e6})
    return {"imports_ms": (start - before_import) / 1e6, "observations": rows}


def compare(sources, camera):
    samples = {"original": [], "candidate": []}
    order = []
    for pair in range(7):
        roles = ["original", "candidate"] if pair % 2 == 0 else ["candidate", "original"]
        order.extend(roles)
        for role in roles:
            command = [sys.executable, __file__, "--single", sources[role], camera]
            samples[role].append(json.loads(subprocess.check_output(command)))
    # Frame 12 prepares the digit references. The board first visibly
    # changes at frame 17; frame 20 is the first delivered numbered grid.
    medians = {}
    for role, runs in samples.items():
        assert all([row["frame"] for row in run["observations"]] == [4, 8, 12, 20] for run in runs)
        medians[role] = {str(frame): median(run["observations"][i]["cumulative_ms"] for run in runs)
                         for i, frame in enumerate((4, 8, 12, 20))}
        medians[role]["imports_and_through_20"] = median(
            run["imports_ms"] + run["observations"][-1]["cumulative_ms"] for run in runs)
    reductions = {k: round(100 * (1 - medians["candidate"][k] / value), 2)
                  for k, value in medians["original"].items()}
    return {"host": platform.platform(), "python": platform.python_version(), "order": order,
            "camera_sha256": sha256(camera.read_bytes()).hexdigest(), "median_cpu_ms": medians,
            "percent_reduction": reductions, "samples": samples}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--single", type=Path)
    parser.add_argument("--original", type=Path)
    parser.add_argument("--candidate", type=Path)
    parser.add_argument("camera", type=Path)
    args = parser.parse_args()
    if args.single:
        report = single(args.single, args.camera)
    else:
        if args.original is None or args.candidate is None:
            parser.error("both source directories are required for a comparison")
        report = compare({"original": args.original, "candidate": args.candidate}, args.camera)
    print(json.dumps(report, indent=2))
