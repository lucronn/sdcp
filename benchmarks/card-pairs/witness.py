"""Check an earlier exposed face, its covered location, and the acknowledged return click."""

import json
import sys
from hashlib import sha256
from pathlib import Path

import numpy as np
from PIL import Image


def patch(photo, point, radius):
    x, y = point
    # Original pixels and center coordinates come directly from the recorded clicks.
    return np.asarray(
        photo.crop((x - radius, y - radius, x + radius, y + radius)).resize(
            (28, 28), Image.Resampling.BOX
        ),
        dtype=np.float32,
    )


def distance(a, b):
    return round(float(np.sqrt(np.mean((a - b) ** 2))), 3)


def produce(run, output, frames, radius):
    packets = json.loads((run / "pictures.json").read_bytes())
    index = {}
    for packet in packets:
        for time, jpeg in [*packet["recent"], (packet["seconds"], packet["image"])]:
            index[round(time * 20)] = jpeg
    turns = list(map(json.loads, (run / "turns.jsonl").read_bytes().splitlines()))
    rows = {r["frame"]: r for r in turns}
    earlier, other, returning, earlier_seen, pair_seen, retained = frames
    keys = {}
    for f in (earlier, other, returning):
        r = rows[f]
        n = rows[f + 4]["previous"]
        assert (
            r["tool"] == "click"
            and n["tool"] == "click"
            and n["ok"]
            and not n.get("error")
            and not n.get("dropped")
        )
        keys[f] = (r["params"]["x"], r["params"]["y"])
    target = keys[returning]
    new = keys[other]
    assert (
        earlier < earlier_seen < other < returning < pair_seen <= retained
        and keys[earlier] == target != new
    )
    assert not any(
        row["tool"] == "click" for row in turns if other < row["frame"] < returning
    )
    saved = output / "witness"
    saved.mkdir(exist_ok=True)
    photos = {}
    for f in (earlier, earlier_seen, other, returning, pair_seen, retained):
        data = (run / "pictures" / (index[f] + ".jpg")).read_bytes()
        assert sha256(data).hexdigest() == index[f]
        dest = saved / (str(f) + ".jpg")
        dest.write_bytes(data)
        with Image.open(dest) as im:
            photos[f] = im.convert("RGB")
    evidence = {
        "earlier_face_vs_later_partner": distance(
            patch(photos[earlier_seen], target, radius),
            patch(photos[returning], new, radius),
        ),
        "earlier_face_vs_covered_target": distance(
            patch(photos[earlier_seen], target, radius),
            patch(photos[returning], target, radius),
        ),
        "original_back_vs_covered_target": distance(
            patch(photos[earlier], target, radius),
            patch(photos[returning], target, radius),
        ),
        "two_exposed_faces": distance(
            patch(photos[pair_seen], target, radius),
            patch(photos[pair_seen], new, radius),
        ),
        "retained_vs_exposed": distance(
            patch(photos[retained], target, radius),
            patch(photos[pair_seen], target, radius),
        ),
    }
    return {
        "frames": frames,
        "earlier_and_return_point": target,
        "partner_point": new,
        "radius": radius,
        "distances": evidence,
        "originals": {str(f): index[f] for f in photos},
    }


if __name__ == "__main__":
    run, output = map(Path, sys.argv[1:3])
    proof = produce(run, output, list(map(int, sys.argv[3:9])), int(sys.argv[9]))
    print(json.dumps(proof, indent=2))
