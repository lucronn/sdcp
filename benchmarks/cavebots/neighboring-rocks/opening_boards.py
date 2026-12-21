"""Verify visible differences between the dated boards before the first dig."""

import gzip
import json
from hashlib import sha256

from PIL import Image
from survey import CENTERS, grid_kind


def opening(study):
    rows = {
        r["frame"]: r
        for r in map(
            json.loads,
            gzip.decompress((study / "turns.jsonl.gz").read_bytes()).splitlines(),
        )
    }
    assert all(not r.get("dig_click") for n, r in rows.items() if n <= 20)
    frames = []
    for f in (16, 20):
        path = study / f"before-dig-{f}.jpg"
        assert (
            sha256(path.read_bytes()).hexdigest() == rows[f]["image_sha256"]
            and rows[f]["cave_scene"] == "battle"
        )
        with Image.open(path) as im:
            im.draft("RGB", (480, 270))
            board = im.convert("RGB").resize((960, 540), Image.Resampling.BILINEAR)
        frames.append({pt: grid_kind(board, pt)[0] for pt in CENTERS})
    a, b = frames
    return {pt: k for pt, k in a.items() if k and b[pt] == k}


def differences(root):
    a, b = (opening(root / n) for n in ("september", "may"))
    return [
        {"point": list(pt), "september": a[pt], "may": b[pt]}
        for pt in sorted(a.keys() & b.keys())
        if a[pt] != b[pt]
    ]
