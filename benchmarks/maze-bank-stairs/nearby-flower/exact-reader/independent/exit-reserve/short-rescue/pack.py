"""Pack the first full game and the original JPEGs retained after its replies."""
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


def pack(run, destination):
    index = run / "junction.jsonl"
    names = {"junction.jsonl"}
    for row in map(json.loads, index.read_bytes().splitlines()):
        digest = row["sha256"]
        assert len(digest) == 64 and all(c in "0123456789abcdef" for c in digest)
        path = Path("junction", digest + ".jpg")
        assert sha256((run / path).read_bytes()).hexdigest() == digest
        names.add(str(path))
    writer = run_path(str(Path(__file__).resolve().parents[1] / "pack.py"))
    writer["pack"](run, destination, extra_files=names)


if __name__ == "__main__":
    pack(*(Path(arg) for arg in sys.argv[1:]))
