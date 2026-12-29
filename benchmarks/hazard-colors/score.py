"""Regenerate a pair's input cameras and rescore all saved SDK responses."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path


def verify(bench, parent, trial):
    source = Path(__file__).with_name("trials.py")
    referee = run_path(str(source))
    pins, trials, crossing, rules = referee["sources"](bench)
    reports = [json.loads(path.read_bytes()) for path in (parent, trial)]
    old, new = reports
    if old["notebook"] == new["notebook"]:
        raise ValueError("Expected different players")
    for key in ("seed", "sdk", "python", "pillow"):
        if old[key] != new[key]:
            raise ValueError("Inconsistent " + key)
    for report in reports:
        if (report["referee"] != sha256(source.read_bytes()).hexdigest()
                or report["dependencies"] != pins or report["fps"] != 20 or report["delay"] != 4):
            raise ValueError("Different referee or clock")
    cases = referee["layouts"](trials, crossing, rules, old["seed"])
    frames = 0
    for case, left, right in zip(cases, old["windows"], new["windows"], strict=True):
        expected = json.loads(json.dumps(case))
        for row in (left, right):
            if {k: row[k] for k in expected} != expected:
                raise ValueError("Different scene or instructions")
        for key, packet in referee["packets"](case, trials.COLORS):
            images = referee["snapshot"](packet)
            if images != left[key]["images"] or images != right[key]["images"]:
                raise ValueError("Different camera pictures")
            frames += len(images)
    for report in reports:
        if referee["summarize"](report["windows"]) != report["summary"]:
            raise ValueError("Incorrect response counts")
    gain = new["summary"]["hits"] - old["summary"]["hits"]
    return dict(seed=old["seed"], verified_frames_per_player=frames,
                parent=old["notebook"], trial=new["notebook"],
                before=old["summary"], after=new["summary"],
                gain=gain, passed=gain > 0 and new["summary"]["passed"])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("benchmarks", "parent", "trial"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    result = verify(args.benchmarks.resolve(), args.parent, args.trial)
    print(json.dumps(result, indent=2))
    if not result["passed"]:
        raise SystemExit("Qualification thresholds missed")
