"""Reproduce the four uncredited card prints photographed after the registered selection decision."""

import argparse
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from audit import assemble, read, scorer
from pictured_matches import CENTERS, centered_face, native_point, vacant

# These are manual annotations of the archived games, outside the player and selection rules.
PRINTS = {
    "c": (
        (0, 3, 313, 348, "Buses"),
        (6, 7, 481, 505, "Ambulances"),
        (8, 1, 545, 569, "Trains"),
    ),
    "d": ((4, 1, 313, 348, "Buses"),),
}


def check(make):
    results = read(HERE / "results.json")
    fonts = HERE.parents[3] / "site/fonts"
    label = ImageFont.truetype(str(fonts / "barlow-semibold.ttf"), 23)
    small = ImageFont.truetype(str(fonts / "dm-sans.ttf"), 16)
    canvas = Image.new("RGB", (690, 650), "#f6f3ed")
    pen = ImageDraw.Draw(canvas)
    boxes = []
    entries = []
    with TemporaryDirectory() as tmp:
        for board, examples in PRINTS.items():
            name = "trial-" + board
            archive = Path(tmp) / (name + ".tar")
            files, packets = assemble(
                HERE / name, HERE / ("parent-" + board) / "capture.tar.gz", archive
            )
            clock = {round(t * 20): key for p in packets for t, key in p["recent"]}
            turns = [json.loads(s) for s in files["turns.jsonl"].splitlines()]
            clicks = [
                (r, ack["previous"])
                for r, ack in zip(turns, turns[1:])
                if r["tool"] == "click"
            ][1:]
            size = (packets[0]["info"]["width"], packets[0]["info"]["height"])
            centers = [native_point(x, y, size) for x, y in CENTERS]

            def cell(row):
                return next(
                    i
                    for i, (x, y) in enumerate(centers)
                    if abs(row["params"]["x"] - x) < 10
                    and abs(row["params"]["y"] - y) < 10
                )

            confirmed = {
                frozenset(m["cells"]) for m in results["games"][name]["matches"]
            }
            with tarfile.open(archive) as bundle:

                def picture(tick):
                    with Image.open(
                        BytesIO(
                            bundle.extractfile(
                                "pictures/" + clock[tick] + ".jpg"
                            ).read()
                        )
                    ) as img:
                        return img.convert("RGB")

                def square(tick, cell):
                    cx, cy = centers[cell]
                    return picture(tick).crop((cx - 60, cy - 60, cx + 60, cy + 60))

                for a, b, exposed, cleared, description in examples:
                    assert frozenset((a, b)) not in confirmed
                    selections = [
                        (x, y)
                        for x, y in zip(clicks[::2], clicks[1::2])
                        if cell(x[0]) == a
                        and cell(y[0]) == b
                        and y[0]["frame"] < exposed
                    ]
                    ((first, second),) = selections
                    assert all(
                        ack.get("ok") is True
                        and not any(
                            ack.get(k) for k in ("error", "dropped", "replaced")
                        )
                        for _, ack in (first, second)
                    )
                    assert all(
                        not scorer["aligned_icons"](
                            centered_face(picture(t), a, True),
                            centered_face(picture(t), b, True),
                            True,
                        )
                        for t in (exposed, exposed + 1)
                    )
                    assert all(
                        vacant(np.asarray(square(t, i), dtype=np.int16))
                        for i in (a, b)
                        for t in (cleared, cleared + 1)
                    )
                    y = 8 + len(entries) * 160
                    pen.text(
                        (16, y),
                        description + "   ·   " + board.upper(),
                        fill="#193235",
                        font=label,
                    )
                    pen.text(
                        (314, y + 5),
                        f"Faces   {exposed / 20:.2f} s",
                        anchor="ra",
                        fill="#48595d",
                        font=small,
                    )
                    pen.text(
                        (372, y + 5),
                        f"Both squares empty   {cleared / 20:.2f} s",
                        fill="#48595d",
                        font=small,
                    )
                    for x, (tick, i) in zip(
                        (34, 172, 386, 524),
                        ((exposed, a), (exposed, b), (cleared, a), (cleared, b)),
                        strict=True,
                    ):
                        patch = square(tick, i)
                        canvas.paste(patch, (x, y + 34))
                        boxes.append((x, y + 34, x + 120, y + 154))
                    entries.append(
                        dict(
                            shuffle=board,
                            cells=[a, b],
                            description=description,
                            clicks_s=[first[0]["seconds"], second[0]["seconds"]],
                            faces_s=exposed / 20,
                            both_empty_s=cleared / 20,
                            two_face_comparisons=[False, False],
                            photographs={
                                str(t): clock[t]
                                for t in (exposed, exposed + 1, cleared, cleared + 1)
                            },
                        )
                    )
    png = HERE / "uncredited-prints.png"
    record = HERE / "uncredited-prints.json"
    if make:
        canvas.save(png)
        record.write_text(json.dumps(entries, indent=2) + "\n")
    else:
        assert read(record) == entries
        with Image.open(png) as original:
            assert original.size == canvas.size
            for box in boxes:
                assert (
                    original.convert("RGB").crop(box).tobytes()
                    == canvas.crop(box).tobytes()
                )
    print(
        "Four uncredited pairs checked against accepted clicks and sixteen source photograph timestamps."
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--render", action="store_true")
    check(cli.parse_args().render)
