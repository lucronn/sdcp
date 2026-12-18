"""Save complete decision ledgers and original pictures for the changed routes."""

import json, gzip, sys
from hashlib import sha256
from pathlib import Path
from score import HERE, decisions, observed_crossing, pickups, walk


def keep(raw, dest, *, linux=False):
    if linux:
        sys.path.insert(0, str(HERE.parent / "maze-harvest-memory"))
        from prefix import pack

        pack(raw, dest)
    else:
        sys.path.insert(0, str(HERE.parent / "maze-reserves/current-april"))
        from collect import write

        write(raw, dest)
    path = raw / "pairs.jsonl"
    ev = (
        [json.loads(l) for l in path.read_bytes().splitlines()]
        if path.is_file()
        else []
    )
    (dest / "pairs.json").write_text(json.dumps(ev, indent=2) + "\n")
    with gzip.open(dest / "run.json.gz") as f:
        payload = json.load(f)
    rows = {r["frame"]: r for r in payload["rows" if linux else "turns"]}
    pics = {int(p.stem.split("-")[-1]): p for p in raw.glob("divergence-*.jpg")}
    want = set(sorted(pics)[:3])
    for i, e in enumerate(decisions(ev)):
        f = e["frame"]
        source, end = e["witness"]
        want.update([source, end, f, f + 4, f + 8])
        seg = walk(rows, f)
        got = pickups(seg, e["targets"])
        want.update(x["frame"] for x in got)
        exit = observed_crossing(rows, f)
        if exit:
            want.add(exit[-1]["frame"])
            if i == 0:
                next_exit = observed_crossing(rows, exit[-1]["frame"])
                if next_exit:
                    want.add(next_exit[-1]["frame"])
        if i == 0 and got:
            want.update(range(f, min(got[-1]["frame"], f + 128) + 1, 4))
    for f in sorted(want & pics.keys()):
        buf = pics[f].read_bytes()
        h = sha256(buf).hexdigest()
        assert h == rows[f]["image_sha256"]
        (dest / "pictures" / (h + ".jpg")).write_bytes(buf)


if __name__ == "__main__":
    keep(*(Path(x) for x in sys.argv[1:3]), linux="--linux" in sys.argv)
