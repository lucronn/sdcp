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


def centered_face(pic, i, native=False):
    x, y = CENTERS[i]
    if native:
        cx, cy = native_point(x, y, pic.size)
        radius = round(47 * pic.width / 960)
        return np.asarray(
            pic.crop((cx - radius, cy - radius, cx + radius, cy + radius)),
            dtype=np.int16,
        )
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


def printed_icons(a, b, center_native=False):
    if same_icons(a, b):
        return True
    if not center_native:
        return False
    ink_a = np.argwhere(a.min(axis=2) > 220)
    ink_b = np.argwhere(b.min(axis=2) > 220)
    if not len(ink_a) or not len(ink_b):
        return False
    # Use the measured centers of the two printed shapes. A large displacement
    # is an animation or a different icon, not pixel rounding.
    dy, dx = np.rint(ink_b.mean(axis=0) - ink_a.mean(axis=0)).astype(int)
    if max(abs(dx), abs(dy)) > 2:
        return False
    h, w = a.shape[:2]
    return same_icons(a[2:-2, 2:-2], b[2 + dy : h - 2 + dy, 2 + dx : w - 2 + dx])


def score(archive, save=None, native_faces=False, center_native=False, *, icons=printed_icons):
    assert not center_native or native_faces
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

    @lru_cache(maxsize=320)
    def face(key, cell):
        if not native_faces:
            return patches(key)[cell]
        with Image.open(io.BytesIO(data[key])) as frame:
            return centered_face(frame.convert("RGB"), cell, native=True)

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
        earlier_face = face(index[second], a)
        next_card = clicks[j + 1][0] if j + 1 < len(clicks) else last_frame
        # Two matching faces must appear before the next choice. Their falling
        # animation can finish after play advances elsewhere on the board.
        reused = next((t for t, cell in clicks[j + 1 :] if cell in (a, b)), last_frame)
        stop = min(last_frame, reused, second + 120)
        exposed = cleared = None
        prev_same = prev_empty = False
        for t in range(second + 1, stop + 1):
            cells = patches(index[t])
            first_face = face(index[t], a)
            same = icons(
                first_face, face(index[t], b), center_native
            ) and icons(earlier_face, first_face, center_native)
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
    parser.add_argument(
        "--native-faces",
        action="store_true",
        help="Compare printed icons at original camera resolution",
    )
    parser.add_argument(
        "--center-native",
        action="store_true",
        help="Compare the original printed shapes at their measured ink centers",
    )
    print(json.dumps(score(**vars(parser.parse_args())), indent=2))
