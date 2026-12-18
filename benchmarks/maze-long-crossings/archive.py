"""Keep original pictures at measured decisions, restarts, peaks and route boundaries."""

import gzip
import json
import sys
from hashlib import sha256
from pathlib import Path

from measure import PARENT, observed_crossing

sys.path.insert(0, str(PARENT))
from archive_run import archive


def select(run, dest):
    data = json.loads(gzip.decompress((dest / "run.json.gz").read_bytes()))
    rows = {r["frame"]: r for r in data["turns"]}
    pictures = dest / "pictures"
    retain = {
        attempt[k]["sha256"]
        for attempt in data["attempts"]
        for k in ("opening", "peak", "depletion")
        if attempt.get(k)
    }
    extra = {int(f.stem.split("-")[-1]): f for f in run.glob("divergence-*.jpg")}
    frames = set(sorted(extra)[:3])
    for e in json.loads((dest / "harvest.json").read_bytes()):
        f = e["frame"]
        if e["kind"] == "begin":
            tape = e["plan"]
            frames.update(
                [f, tape[0]["frame"], tape[-1]["frame"], f + 4 * (len(tape) - 1)]
            )
            route = observed_crossing(rows, f)
            if route:
                frames.add(route[-1]["frame"])
        elif e["remaining_after"] == 0:
            frames.update([f - 4, f])
    retain.update(rows[f]["image_sha256"] for f in frames if f in rows)
    raw = {rows[f]["image_sha256"]: p for f, p in extra.items()}
    for picture in pictures.glob("*.jpg"):
        if picture.stem not in retain:
            original = raw[picture.stem].read_bytes()
            assert (
                sha256(original).hexdigest() == picture.stem
                and picture.read_bytes() == original
            )
            picture.unlink()


if __name__ == "__main__":
    src, dst = map(Path, sys.argv[1:3])
    archive(src, dst)
    select(src, dst)
