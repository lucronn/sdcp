"""Compare all 45 location pairs and verify the empty board and returned chooser."""

import gzip
import json
import sys
from hashlib import sha256
from itertools import combinations
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from pictured_matches import centered_face, printed_icons


def audit(folder, matches, contact=None, *, icons=printed_icons):
    with gzip.open(folder / "pictures.json.gz", "rt") as file:
        packets = json.load(file)
    index = {
        round(t * 20): key
        for p in packets
        for t, key in [*p["recent"], (p["seconds"], p["image"])]
    }
    faces = {}
    wanted = set()
    if contact:
        sheet = Image.new("RGB", (900, 370), "#faf7ec")
        draw = ImageDraw.Draw(sheet)
    for k, m in enumerate(matches["matches"]):
        t = m["both_faces"]
        source = folder / "witness" / f"{t}.jpg"
        assert sha256(source.read_bytes()).hexdigest() == index[t]
        with Image.open(source) as photo:
            for row, i in enumerate(m["cells"]):
                faces[i] = centered_face(photo, i, native=True)
                if contact:
                    patch = Image.fromarray(faces[i].astype("uint8")).resize(
                        (150, 150), Image.Resampling.NEAREST
                    )
                    sheet.paste(patch, (k * 180 + 15, row * 160 + 10))
        wanted.add(tuple(sorted(m["cells"])))
        if contact:
            draw.text((k * 180 + 15, 334), f"{t / 20:.2f} s", fill="#142b30")
    if contact:
        sheet.save(contact, quality=92)
    found = {
        cells
        for cells in combinations(sorted(faces), 2)
        if icons(faces[cells[0]], faces[cells[1]], True)
    }
    assert len(faces) == 10 and found == wanted and len(found) == 5

    def playfield(path, t):
        assert sha256(path.read_bytes()).hexdigest() == index[t]
        with Image.open(path) as im:
            w, h = im.size
            return np.asarray(
                im.crop(
                    (
                        round(0.085 * w),
                        round(0.11 * h),
                        round(0.915 * w),
                        round(0.895 * h),
                    )
                ),
                dtype=np.int16,
            )

    cleared_at = 800
    assert cleared_at > matches["matches"][-1]["both_vacant"]
    empty = playfield(folder / "empty-board.jpg", cleared_at)
    blank = float((np.abs(empty - 230) <= 15).all(axis=2).mean())
    first = playfield(folder / "opening.jpg", 4)
    final = playfield(folder / "finish.jpg", max(index))
    menu_delta = float(np.abs(final - first).mean())
    assert blank > 0.998 and menu_delta < 2 and np.abs(empty - first).mean() > 12
    return {
        "possible_pairs": 45,
        "correct_pairs": len(found),
        "other_combinations_rejected": 45 - len(found),
        "all_squares_empty_at_s": cleared_at / 20,
        "empty_area_fraction": round(blank, 5),
        "returned_chooser_at_s": max(index) / 20,
        "chooser_mean_channel_difference": round(menu_delta, 3),
    }


if __name__ == "__main__":
    folder = HERE / "smaller-candidate"
    print(
        json.dumps(
            audit(
                folder,
                json.loads((folder / "matches.json").read_bytes()),
                HERE / "five-pairs.jpg",
            ),
            indent=2,
        )
    )
