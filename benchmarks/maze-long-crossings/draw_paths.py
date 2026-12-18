"""Overlay two observed player paths on the original picture at each decision."""

import gzip
import json
from itertools import groupby
from PIL import Image, ImageDraw

from measure import HERE, game, read_controls, observed_crossing, optical
from film import font

EARLIER = "#ffd46f"
RETURN = "#73e0e4"
INK = "#172c33"


def positions(segment):
    return [k for k, _ in groupby(r["maze_tiles"].index("@") for r in segment[:-1])]


def panel(folder, rows, route):
    f, start = route["frame"], route["source_frame"]
    row = rows[f]
    assert optical(folder, row)
    assert row["maze_tiles"] == rows[start]["maze_tiles"]
    old = observed_crossing(rows, start)
    new = observed_crossing(rows, f)
    pa, pb = positions(old), positions(new)
    stairs = row["maze_tiles"].index(">")
    # The exit reappears as an opening on the next floor. Mark it on this floor's original picture.
    cells = pa + pb + [stairs]
    xs = [c % 30 + 0.5 for c in cells]
    ys = [c // 30 + 0.5 for c in cells]
    W, H = 492, 356
    with Image.open(folder / "pictures" / (row["image_sha256"] + ".jpg")) as original:
        w, h = original.size
        cell = min(w / 30, h / 22)
        ox, oy = (w - 30 * cell) / 2, (h - 20 * cell) / 2
        span = max(max(xs) - min(xs) + 2.5, (max(ys) - min(ys) + 2.5) * W / H)
        width = span * cell
        height = width * H / W
        left = max(0, min(w - width, ox + (max(xs) + min(xs)) * cell / 2 - width / 2))
        top = max(0, min(h - height, oy + (max(ys) + min(ys)) * cell / 2 - height / 2))
        scene = original.convert("RGB").resize(
            (W, H),
            Image.Resampling.LANCZOS,
            box=(left, top, left + width, top + height),
        )

    def xy(c):
        return (
            (ox + (c % 30 + 0.5) * cell - left) * W / width,
            (oy + (c // 30 + 0.5) * cell - top) * H / height,
        )

    layer = ImageDraw.Draw(scene)
    for path, stroke, line_width in ((pa, EARLIER, 8), (pb, RETURN, 3)):
        layer.line([xy(c) for c in path], fill=stroke, width=line_width, joint="curve")
    x, y = xy(pa[0])
    layer.ellipse((x - 5, y - 5, x + 5, y + 5), fill="white", outline=INK, width=2)
    x, y = xy(stairs)
    layer.rectangle((x - 6, y - 6, x + 6, y + 6), outline="white", width=2)
    return scene


def render():
    folder = HERE / "april"
    rows = {
        r["frame"]: r
        for r in json.loads(gzip.decompress((folder / "run.json.gz").read_bytes()))[
            "turns"
        ]
    }
    result = game("april", folder, read_controls("april"))
    routes = [
        next(r for r in result["routes"] if r["floor"] == level and r["steps"] > 32)
        for level in (6, 8)
    ]
    im = Image.new("RGB", (1090, 635), "#f7f5ef")
    d = ImageDraw.Draw(im)
    d.text(
        (34, 19), "Two routes the maze agent remembered", font=font(37, True), fill=INK
    )
    d.text(
        (36, 76), "Player positions on two visits to each room", font=font(20), fill=INK
    )
    for x, color, label in (
        (555, EARLIER, "Earlier path"),
        (746, RETURN, "Return path"),
    ):
        d.line((x, 90, x + 31, 90), fill=INK, width=9)
        d.line((x, 90, x + 31, 90), fill=color, width=5)
        d.text((x + 40, 77), label, font=font(19), fill=INK)
    for x, r in zip((35, 564), routes):
        d.text((x, 122), f"Floor {r['floor']}", font=font(26, True), fill=INK)
        im.paste(panel(folder, rows, r), (x, 165))
        actual = r["observed_crossing"]["actual_exit"]["battery"]
        d.text(
            (x, 542),
            f"Expected {r['projected_exit']} charge  ·  arrived with {actual}",
            font=font(21, True),
            fill=INK,
        )
        c = r["observed_crossing"]
        message = (
            f"Same {c['return_arrows']} arrows, one extra wait."
            if c["same_arrows"] and c["return_decisions"] == c["source_decisions"] + 1
            else f"{c['source_arrows']} earlier arrows, {c['return_arrows']} on the return."
        )
        d.text((x, 584), message, font=font(19), fill="#465a60")
    im.save(HERE / "route-comparison.png")


if __name__ == "__main__":
    render()
