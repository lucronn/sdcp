"""Archive a normal maze practice and each extra original JPEG kept by record_pair.py."""

import argparse
import gzip
import json
import sys
from hashlib import sha256
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "maze-reserves/current-april")
)
from collect import write


def save(run, destination):
    write(run, destination)
    with gzip.open(destination / "run.json.gz") as source:
        turns = {t["frame"]: t["image_sha256"] for t in json.load(source)["turns"]}
    for image in run.glob("divergence-*.jpg"):
        frame = int(image.stem.split("-")[1])
        jpg = image.read_bytes()
        assert sha256(jpg).hexdigest() == turns[frame]
        (destination / "pictures" / (turns[frame] + ".jpg")).write_bytes(jpg)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    save(args.run, args.destination)
