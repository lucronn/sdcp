"""Join the participant's actual resolved inputs with the ordinary organizer's return ledger."""

import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "maze-flower-arrivals"))
from collect_run import export


def collect(raw, dest):
    export(raw, dest)
    with gzip.open(dest / "run.json.gz") as source:
        turns = json.load(source)["turns"]
    data = (raw / "navigator.jsonl").read_bytes()
    rows = list(map(json.loads, data.splitlines()))
    for trace, turn in zip(rows, turns, strict=True):
        assert (trace["frame"], trace["tool"], trace["params"]) == (
            turn["frame"],
            turn["tool"],
            turn["params"],
        )
        if trace["resolved"] is None:
            file = raw / "opening" / f"{trace['frame']:05}.jpg"
            photo = file.read_bytes()
            assert sha256(photo).hexdigest() == turn["image_sha256"]
            (dest / "pictures" / (turn["image_sha256"] + ".jpg")).write_bytes(photo)
    (dest / "navigator.jsonl.gz").write_bytes(gzip.compress(data, mtime=0))


if __name__ == "__main__":
    collect(*(Path(p) for p in sys.argv[1:]))
