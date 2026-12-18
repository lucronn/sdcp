"""Keep the original scored pictures and the observed decision and exit of each resumed route."""

import gzip
import json
import sys
from hashlib import sha256
from pathlib import Path

from score import HERE, observed_crossing

sys.path.insert(0, str(HERE.parent / "maze-harvest-memory"))
from archive_run import archive


def finishes(run):
    log = run / "finish.jsonl"
    return (
        [json.loads(l) for l in log.read_bytes().splitlines()] if log.exists() else []
    )


def frames(events, rows):
    selected = set()
    for e in events:
        f, s, end = e["frame"], e["source"], e["source_end"]
        for i in range(-12, 1, 4):
            selected.update([f + i, s + i])
        span = end - s
        selected.update([f + 4, s + 4, end, f + span])
        if span <= 32:
            selected.update(range(f, f + span + 1, 4))
            selected.update(range(s, end + 1, 4))
        actual = observed_crossing(rows, f)
        if actual:
            selected.add(actual[-1]["frame"])
    return selected


def keep(run, out):
    archive(run, out)
    data = json.loads(gzip.decompress((out / "run.json.gz").read_bytes()))
    rows = {r["frame"]: r for r in data["turns"]}
    events = finishes(run)
    (out / "finish.json").write_text(json.dumps(events, indent=2) + "\n")
    want = frames(events, rows)
    pics = {int(p.stem.split("-")[-1]): p for p in run.glob("divergence-*.jpg")}
    want.update(sorted(pics)[:3])
    # Also retain the measured parent fork when a run reached it without activating memory.
    if data["practice"]["practice_date"] == "2026-04-17":
        want.update([1380, 1396, 3660, 3676])
    retain = {
        a[k]["sha256"]
        for a in data["attempts"]
        for k in ("opening", "peak", "depletion")
        if a.get(k)
    }
    retain.update(rows[f]["image_sha256"] for f in want if f in rows)
    copies = {rows[f]["image_sha256"]: p for f, p in pics.items()}
    for p in (out / "pictures").glob("*.jpg"):
        if p.stem not in retain:
            original = copies[p.stem].read_bytes()
            assert sha256(original).hexdigest() == p.stem and p.read_bytes() == original
            p.unlink()


if __name__ == "__main__":
    keep(*(Path(x) for x in sys.argv[1:3]))
