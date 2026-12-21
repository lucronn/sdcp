"""Retain original decision pictures off the contestant thread during ordinary flight practice."""
import argparse
import hashlib
import sys
from datetime import date
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("notebook", type=Path)
    parser.add_argument("official", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("salt")
    parser.add_argument("--minutes", type=float, default=1.5)
    args = parser.parse_args()
    sys.path.insert(0, str(args.project.resolve()))
    from practice_notebook import Observations, official_dataset, practice

    output = args.output.resolve()
    if output.exists():
        parser.error("Use a new output directory")
    original_record = Observations.record

    def record(observer, log, packet, reply, elapsed_ms):
        image = packet["image"]
        folder = observer.folder / "decision-pictures"
        folder.mkdir(exist_ok=True)
        name = hashlib.sha256(image).hexdigest() + ".jpg"
        target = folder / name
        if not target.exists():
            target.write_bytes(image)
        return original_record(observer, log, packet, reply, elapsed_ms)

    args.games = "asteroid_capitalist"
    args.practice_date = date(2026, 7, 23)
    args.practice_seed_salt = args.salt
    args.hash_frames = True
    args.reuse_tool_catalog = True
    Observations.record = record
    try:
        with official_dataset(args.official.resolve()) as dataset:
            practice(args, dataset)
    finally:
        Observations.record = original_record


if __name__ == "__main__":
    main()
