"""Include the photographed maze tile readings so a later arrival can match at a different turn."""

import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "maze-title-screen"))
from pack import pack


def collect(run, destination):
    pack(run, destination)
    path = destination / (run.name + ".json.gz")
    receipt = json.loads(gzip.decompress(path.read_bytes()))
    raw = (run / "turns.jsonl").read_bytes()
    assert sha256(raw).hexdigest() == receipt["sources"]["turns.jsonl"]
    for packed, source in zip(receipt["turns"], raw.splitlines(), strict=True):
        source = json.loads(source)
        assert (
            source["frame"] == packed["frame"]
            and source["image_sha256"] == packed["image_sha256"]
        )
        packed["board"] = source.get("maze_tiles")
    text = json.dumps(receipt, separators=(",", ":")).encode()
    path.write_bytes(gzip.compress(text, mtime=0))


if __name__ == "__main__":
    collect(*map(Path, sys.argv[1:]))
