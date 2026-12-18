"""Retain selected post-opening JPEGs only if they match the first race byte for byte."""

import argparse
import gzip
import json
import sys
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

FRAMES = (240, 248, 252, 296, 300, 344, 348, 352, 360, 368, 372, 376, 396)


def recover(args):
    sys.path.insert(0, str(args.project.resolve()))
    import practice_notebook as practice

    reference = args.archive.resolve()
    receipt = json.loads((reference / "practice.json").read_bytes())
    assert sha256(args.notebook.read_bytes()).hexdigest() == receipt["notebook_sha256"]
    rows = {
        r["frame"]: r
        for r in map(
            json.loads,
            gzip.decompress((reference / "turns.jsonl.gz").read_bytes()).splitlines(),
        )
    }
    pictures = args.destination.resolve()
    pictures.mkdir(parents=True, exist_ok=False)
    record = practice.Observations.record

    def retain(observer, log, packet, reply, elapsed_ms):
        record(observer, log, packet, reply, elapsed_ms)
        frame = packet["frame"]
        data = packet["image"]
        if frame in FRAMES and sha256(data).hexdigest() == rows[frame]["image_sha256"]:
            (pictures / f"{frame:05d}.jpg").write_bytes(data)

    practice.Observations.record = retain
    try:
        practice.practice(
            SimpleNamespace(
                notebook=args.notebook,
                output=args.run,
                games="off_line",
                minutes=0.35,
                practice_date=practice.practice_day(receipt["practice_date"]),
                hash_frames=True,
                profile_decisions=True,
                reuse_tool_catalog=True,
            ),
            args.official.resolve(),
        )
    finally:
        practice.Observations.record = record
    print(
        "Original frame hashes recovered",
        sorted(int(p.stem) for p in pictures.glob("*.jpg")),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("project", "official", "archive", "notebook", "run", "destination"):
        parser.add_argument(name, type=Path)
    recover(parser.parse_args())
