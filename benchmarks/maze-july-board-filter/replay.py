"""Replay and time one complete observed July game with each frozen native navigator."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def manifest(capture, destination):
    rows = [json.loads(line) for line in (capture / "navigator.jsonl").read_text().splitlines()]
    destination.mkdir()
    pictures = {row["image"] for row in rows}
    for key in pictures:
        (destination / (key + ".jpg")).symlink_to((capture / "pictures" / (key + ".jpg")).resolve())
    frames = [dict(frame=row["frame"], sha256=row["image"]) for row in rows]
    (destination / "manifest.json").write_text(json.dumps(frames) + "\n")


def paired(host, parent, candidate, official, capture):
    runs = []
    for index in range(-1, 7):
        order = ("candidate", "parent") if index % 2 == 0 else ("parent", "candidate")
        readings = {}
        for role in order:
            runtime = candidate if role == "candidate" else parent
            args = [sys.executable, str(HERE / "replay.py"), "one", role,
                    str(runtime), str(official), str(capture)]
            readings[role] = json.loads(subprocess.check_output(args))
        if index >= 0:
            runs.append(dict(order=order, readings=readings))
    return dict(host=host, pairs=runs)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    make = commands.add_parser("manifest")
    make.add_argument("capture", type=Path)
    make.add_argument("destination", type=Path)
    one = commands.add_parser("one")
    one.add_argument("role", choices=("parent", "candidate"))
    one.add_argument("runtime", type=Path)
    pairs = commands.add_parser("pairs")
    pairs.add_argument("host", choices=("mac", "linux"))
    pairs.add_argument("parent", type=Path)
    pairs.add_argument("candidate", type=Path)
    for sub in (one, pairs):
        sub.add_argument("official", type=Path)
        sub.add_argument("capture", type=Path)
    a = parser.parse_args()
    if a.command == "manifest":
        manifest(a.capture, a.destination)
    elif a.command == "pairs":
        print(json.dumps(paired(a.host, a.parent, a.candidate, a.official, a.capture), indent=2))
    else:
        sys.path.insert(0, str(HERE.parent / "maze-last-flower-move"))
        from bench import run_one
        print(json.dumps(run_one(a.role, "navigator", a.runtime, a.official, a.capture, HERE / "identity.json")))
