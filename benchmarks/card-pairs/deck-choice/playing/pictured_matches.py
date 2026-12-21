"""Count matching cards that were clicked, appeared together and left their squares."""

import argparse
import io
import json
import tarfile
from functools import lru_cache
from hashlib import sha256
from itertools import pairwise
from pathlib import Path

import numpy as np
from PIL import Image

# Read from the native 960 × 800 board. This geometry is used only by the grader.
CENTERS = [
    (x, y)
    for y, xs in [
        (196, [276, 480, 684]),
        (400, [174, 378, 582, 786]),
        (604, [276, 480, 684]),
    ]
    for x in xs
]


def native_point(x, y, size):
    w, h = size
    assert (w, h) in ((960, 800), (840, 700))
    return round(x * w / 960), round(y * h / 800)


def centered_face(pic, i):
    x, y = CENTERS[i]
    patch = pic.crop(
        (
            *native_point(x - 47, y - 47, pic.size),
            *native_point(x + 47, y + 47, pic.size),
        )
    )
    return np.asarray(patch.resize((32, 32), Image.Resampling.BOX), dtype=np.int16)


def same_icons(a, b):
    # Both pictures must show a colored card and a white printed icon. Compare
    # the foreground shape as well as color so two similar backgrounds cannot win.
    ink_a, ink_b = a.min(axis=2) > 220, b.min(axis=2) > 220
    return bool(
        min((np.ptp(p, axis=2) > 25).mean() for p in (a, b)) > 0.24
        and min(ink_a.mean(), ink_b.mean()) > 0.06
        and (ink_a & ink_b).sum() / (ink_a | ink_b).sum() > 0.86
        and np.abs(a - b).mean() < 10
    )


def vacant(patch):
    return np.max(np.abs(patch - 230)) <= 15


def score(archive, save=None):
    with tarfile.open(archive) as source:
        packets = json.load(source.extractfile("pictures.json"))
        rows = [json.loads(x) for x in source.extractfile("turns.jsonl")]
        index = {
            round(t * 20): key
            for p in packets
            for t, key in [*p["recent"], (p["seconds"], p["image"])]
        }
        data = {
            Path(m.name).stem: source.extractfile(m).read()
            for m in source
            if m.name.startswith("pictures/")
        }
    assert set(index.values()) == set(data) and all(
        sha256(v).hexdigest() == k for k, v in data.items()
    )
    size = packets[0]["info"]["width"], packets[0]["info"]["height"]
    centers = [native_point(x, y, size) for x, y in CENTERS]
    clicks = []
    for row, following in pairwise(rows):
        if row["tool"] != "click":
            continue
        reply = following["previous"]
        assert reply.get("ok") is True and reply.get("tool") == "click"
        assert not any(reply.get(k) for k in ("dropped", "replaced", "error"))
        x, y = row["params"]["x"], row["params"]["y"]
        cell = next(
            (
                i
                for i, (cx, cy) in enumerate(centers)
                if abs(x - cx) < 10 and abs(y - cy) < 10
            ),
            None,
        )
        clicks.append((row["frame"], cell))
    assert clicks and clicks[0][1] is None
    assert all(cell is not None for _, cell in clicks[1:])

    @lru_cache(maxsize=160)
    def patches(key):
        with Image.open(io.BytesIO(data[key])) as frame:
            assert frame.size == size
            return [centered_face(frame.convert("RGB"), i) for i in range(len(CENTERS))]

    # An unoccluded part of the top row of the first player's original covered board.
    reference = Path(__file__).resolve().parent / "opening-only" / "finish.jpg"
    with Image.open(reference) as ref:
        back = centered_face(ref, 1)

    def covered_count(key):
        return sum(np.abs(p - back).mean() < 10 for p in patches(key))

    last_frame = max(index)
    first_board = next(
        (
            t
            for t in sorted(index)
            if covered_count(index[t]) >= 5
            and covered_count(index[min(t + 1, last_frame)]) >= 5
        ),
        None,
    )
    assert first_board and first_board > clicks[0][0]
    matches = []
    finished = set()
    for j in range(2, len(clicks)):
        (first, a), (second, b) = clicks[j - 1 : j + 1]
        if a == b or a in finished or b in finished:
            continue
        if any(
            np.abs(patches(index[t])[cell] - back).mean() > 15
            for t, cell in ((first, a), (second, b))
        ):
            continue
        earlier_face = patches(index[second])[a]
        next_card = clicks[j + 1][0] if j + 1 < len(clicks) else last_frame
        # Two matching faces must appear before the next choice. Their falling
        # animation can finish after play advances elsewhere on the board.
        reused = next((t for t, cell in clicks[j + 1 :] if cell in (a, b)), last_frame)
        stop = min(last_frame, reused, second + 120)
        exposed = cleared = None
        prev_same = prev_empty = False
        for t in range(second + 1, stop + 1):
            cells = patches(index[t])
            same = same_icons(cells[a], cells[b]) and same_icons(earlier_face, cells[a])
            if exposed is None and t <= next_card and prev_same and same:
                exposed = t - 1
            empty = exposed is not None and vacant(cells[a]) and vacant(cells[b])
            if prev_empty and empty:
                cleared = t - 1
                break
            prev_empty, prev_same = empty, same
        if cleared is not None:
            finished.update((a, b))
            matches.append(
                {
                    "cells": [a, b],
                    "click_frames": [first, second],
                    "both_faces": exposed,
                    "both_vacant": cleared,
                    "seconds": cleared / 20,
                }
            )
    ticks = sorted(
        {
            clicks[0][0],
            first_board,
            *(
                t
                for match in matches
                for t in (
                    match["both_faces"],
                    match["both_faces"] + 1,
                    match["both_vacant"],
                    match["both_vacant"] + 1,
                )
            ),
        }
    )
    if save:
        save.mkdir(parents=True, exist_ok=True)
        for t in ticks:
            (save / f"{t}.jpg").write_bytes(data[index[t]])
    return {
        "menu_requested_at_s": clicks[0][0] / 20,
        "first_board_s": first_board / 20,
        "board_clicks": len(clicks) - 1,
        "matches": matches,
        "pictured_pairs": len(matches),
        "originals": {str(t): index[t] for t in ticks},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--save", type=Path)
    print(json.dumps(score(**vars(parser.parse_args())), indent=2))
