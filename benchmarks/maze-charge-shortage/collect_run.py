"""Keep the normal organizer export and source pictures for decisions that kept the ordinary route."""

import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "maze-battery-pairs"))
from pack import keep
from score import observed_crossing


def collect_run(raw, dest):
    keep(raw, dest)
    with gzip.open(dest / "run.json.gz") as f:
        rows = {t["frame"]: t for t in json.load(f)["turns"]}
    events = json.loads((dest / "pairs.json").read_bytes())
    seen_exits = set()
    frames = set()
    for event in events:
        if event["witness"] is None or event["before"] or event["result"]:
            continue
        f = event["frame"]
        crossing = observed_crossing(rows, f)
        if not crossing:
            continue
        exit_frame = crossing[-1]["frame"]
        if exit_frame in seen_exits:
            continue
        seen_exits.add(exit_frame)
        earlier, earlier_exit = event["witness"]
        frames.update((earlier, earlier_exit, f, exit_frame))
    for f in sorted(frames):
        src = raw / f"divergence-{f}.jpg"
        dst = dest / "pictures" / (rows[f]["image_sha256"] + ".jpg")
        if src.exists():
            data = src.read_bytes()
            assert sha256(data).hexdigest() == rows[f]["image_sha256"]
            dst.write_bytes(data)


if __name__ == "__main__":
    collect_run(*(Path(s) for s in sys.argv[1:3]))
