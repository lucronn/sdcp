"""Independently score observed rejected pairs from an archived 20 Hz game."""

import argparse
import io
import json
import tarfile
from functools import cache
from hashlib import sha256
from itertools import product
from pathlib import Path

import numpy as np
from PIL import Image


def audit(archive, layout):
    points = [(x, y) for y, x in product(layout["ys"], layout["xs"])]
    with tarfile.open(archive) as source:
        rows = [json.loads(line) for line in source.extractfile("turns.jsonl")]
        packets = json.load(source.extractfile("pictures.json"))
        index = {}
        for packet in packets:
            for t, key in [*packet["recent"], (packet["seconds"], packet["image"])]:
                assert index.setdefault(round(t * 20), key) == key
        jpegs = {
            Path(m.name).stem: source.extractfile(m).read()
            for m in source
            if m.name.startswith("pictures/") and m.isfile()
        }
    assert all(sha256(data).hexdigest() == key for key, data in jpegs.items())
    assert set(index.values()) == set(jpegs)

    def samples(key):
        with Image.open(io.BytesIO(jpegs[key])) as photo:
            assert photo.size == (960, 800)
            return np.stack(
                [
                    np.asarray(
                        photo.crop((x - 22, y - 22, x + 22, y + 22)).convert("RGB"),
                        dtype=np.float32,
                    )
                    for x, y in points
                ]
            )

    clicks = []
    for n, row in enumerate(rows):
        if row["tool"] != "click":
            continue
        x, y = row["params"]["x"], row["params"]["y"]
        cells = [
            i
            for i, (cx, cy) in enumerate(points)
            if abs(cx - x) <= 6 and abs(cy - y) <= 6
        ]
        if not cells:  # Opening menu, outside the grid.
            continue
        (cell,) = cells
        reply = rows[n + 1]["previous"] if n + 1 < len(rows) else {}
        accepted = (
            reply.get("ok") is True
            and reply.get("tool") == "click"
            and not any(reply.get(k) for k in ("error", "replaced", "dropped"))
        )
        clicks.append((row["frame"], cell, accepted))
    if not clicks:
        return []
    backs = samples(index[clicks[0][0]])

    @cache
    def appearance(key):
        patch = samples(key)
        rms = np.sqrt(np.mean((patch - backs) ** 2, axis=(1, 2, 3)))
        texture = patch.std(axis=(1, 2)).max(axis=1)
        # A returning fruit card can still shift its printed question mark by
        # a fraction of a pixel in the picture on which the next click is sent.
        return (rms > 40) & (texture > 12), rms < 18

    records = []
    rejected = set()
    for i in range(0, len(clicks) - 1, 2):
        first, a, ok1 = clicks[i]
        second, b, ok2 = clicks[i + 1]
        pair = tuple(sorted((a, b)))
        assert a != b
        repeated = pair in rejected
        opened = returned = None
        until = clicks[i + 2][0] if i + 2 < len(clicks) else max(index)
        previous_open = False
        if ok1 and ok2:
            for frame in range(second + 1, until + 1):
                face, back = appearance(index[frame])
                both_open = bool(face[a] and face[b])
                if previous_open and both_open and opened is None:
                    opened = frame
                if opened is not None and back[a] and back[b]:
                    returned = frame
                    rejected.add(pair)
                    break
                previous_open = both_open
        records.append(
            {
                "cells": [a, b],
                "requests": [first, second],
                "acknowledged": [ok1, ok2],
                "both_exposed": opened,
                "both_covered_again": returned,
                "repeated_known_mismatch": repeated,
            }
        )
    return records


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("board", choices=["fruit", "emoji"])
    args = parser.parse_args()
    study = Path(__file__).resolve().parents[1]
    layout = json.loads((study / "review.json").read_bytes())[args.board + "-trial"][
        "layout"
    ]
    print(json.dumps(audit(args.archive, layout), indent=2))
