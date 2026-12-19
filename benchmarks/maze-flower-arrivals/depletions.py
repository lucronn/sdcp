"""Recover actual zero-charge boards omitted by the motion-only observation ledger."""

from hashlib import sha256
import gzip
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "maze-exits"))
from maze_pixels import read_picture


def recover(folder):
    with gzip.open(folder / "run.json.gz") as stream:
        run = json.load(stream)
    rows = {r["frame"]: r for r in run["turns"]}
    result = []
    for attempt in run["attempts"]:
        event = attempt.get("depletion")
        if not event:
            continue
        row = rows[event["frame"]]
        if row.get("maze_tiles"):
            continue
        digest = row["image_sha256"]
        assert digest == event["sha256"]
        path = folder / "pictures" / (digest + ".jpg")
        assert sha256(path.read_bytes()).hexdigest() == digest
        tiles, hud = read_picture(path)
        assert len(tiles) == 600 and tiles.count("@") == tiles.count(">") == 1
        assert hud["battery"] == 0 and hud["score"] == hud["nutrients"] * hud["floor"]
        if row.get("hud"):
            assert row["hud"] == hud
        result.append(dict(frame=row["frame"], picture=digest, tiles=tiles, hud=hud))
    return result


if __name__ == "__main__":
    parent = HERE.parent / "maze-charge-shortage"
    print(
        json.dumps(
            {day: recover(parent / day) for day in ("april", "september")}, indent=2
        )
    )
