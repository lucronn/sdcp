"""Save each original decision picture, both earlier sources, and the full organizer score ledger."""

from hashlib import sha256
import json
import gzip
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "maze-reserves/current-april"))
from collect import write


def export(raw, dest):
    write(raw, dest)
    log = raw / "arrivals.jsonl"
    ev = [json.loads(l) for l in log.read_bytes().splitlines()] if log.is_file() else []
    (dest / "arrivals.json").write_text(json.dumps(ev, indent=2) + "\n")
    with gzip.open(dest / "run.json.gz") as f:
        rows = {r["frame"]: r for r in json.load(f)["turns"]}
    wanted = set()
    for sample in json.loads((HERE / "mac-replay.json").read_bytes()).get(
        dest.name.split("-")[0], []
    ):
        for frame in (sample["frame"], *sample["witnesses"]):
            wanted.update(range(frame - 8, frame + 9, 4))
    for e in ev:
        if e["kind"] in ("live_dispatch", "choice"):
            for start in (*e["witnesses"], e["frame"]):
                wanted.update(range(start - 8, start + 13, 4))
            if e["kind"] == "choice":
                wanted.update(range(e["frame"] + 16, e["frame"] + 37, 4))
    for source in raw.glob("divergence-*.jpg"):
        wanted.add(int(source.stem.split("-")[-1]))
    for frame in sorted(wanted):
        for prefix in ("flower", "divergence"):
            path = raw / f"{prefix}-{frame}.jpg"
            if not path.exists():
                continue
            jpeg = path.read_bytes()
            h = sha256(jpeg).hexdigest()
            assert h == rows[frame]["image_sha256"]
            (dest / "pictures" / (h + ".jpg")).write_bytes(jpeg)
            break


if __name__ == "__main__":
    export(*(Path(s) for s in sys.argv[1:3]))
