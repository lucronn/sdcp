"""Show the two recorded paths over the identical starting picture in the April games."""

import gzip
import json
from hashlib import sha256
from itertools import groupby

from PIL import Image, ImageDraw

from score import HERE, PARENT, action, observed_crossing
from film import font


def rows(folder):
    with gzip.open(folder / "run.json.gz") as f:
        return {r["frame"]: r for r in json.load(f)["turns"]}


def route(turns, frame):
    segment = observed_crossing(turns, frame)
    assert segment
    room = segment[0]["maze_tiles"]
    stairs = room.index(">")
    points = [k for k, _ in groupby(r["maze_tiles"].index("@") for r in segment[:-1])]
    assert (
        abs(points[-1] // 30 - stairs // 30) + abs(points[-1] % 30 - stairs % 30) == 1
    )
    return (
        points + [stairs],
        sum(action(r)[0] != "skip" for r in segment[:-1]),
        (segment[-1]["frame"] - frame) / 20,
        segment[-1]["hud"]["battery"],
    )


def render():
    new, old = rows(HERE / "april"), rows(PARENT / "april")
    [event] = [
        e
        for e in json.loads((HERE / "april/finish.json").read_bytes())
        if e["floor"] == 8 and e["frame"] == 3660
    ]
    f = event["frame"]
    h = new[f]["image_sha256"]
    p = HERE / "april/pictures" / (h + ".jpg")
    assert h == old[f]["image_sha256"] == sha256(p.read_bytes()).hexdigest()
    routes = [route(turns, f) for turns in (old, new)]
    all_cells = [c for path, *_ in routes for c in path]
    width, height = 470, 340
    with Image.open(p) as original:
        w, h = original.size
        cell = min(w / 30, h / 22)
        ox, oy = (w - 30 * cell) / 2, (h - 20 * cell) / 2
        xs = [ox + (c % 30 + 0.5) * cell for c in all_cells]
        ys = [oy + (c // 30 + 0.5) * cell for c in all_cells]
        scale = max(
            (max(xs) - min(xs) + 3 * cell) / width,
            (max(ys) - min(ys) + 2 * cell) / height,
        )
        left = (max(xs) + min(xs) - scale * width) / 2
        top = (max(ys) + min(ys) - scale * height) / 2
        scene = original.convert("RGB").resize(
            (width, height),
            Image.Resampling.LANCZOS,
            box=(left, top, left + scale * width, top + scale * height),
        )

    def xy(c):
        return (
            (ox + (c % 30 + 0.5) * cell - left) / scale,
            (oy + (c // 30 + 0.5) * cell - top) / scale,
        )

    ink = "#162d34"
    canvas = Image.new("RGB", (1030, 565), "#f6f5f0")
    d = ImageDraw.Draw(canvas)
    d.text((30, 16), "Two steps to the stairs", font=font(37, True), fill=ink)
    d.text(
        (31, 67),
        "Same floor-eight picture and 31 charge. The circle is the start. The square is the exit.",
        font=font(20),
        fill=ink,
    )
    for x, label, color, (path, arrows, elapsed, charge) in zip(
        [30, 530],
        ["Previous agent", "Agent with route memory restored"],
        ["#ffab83", "#66ddd6"],
        routes,
    ):
        d.text((x, 110), label, font=font(25, True), fill=ink)
        panel = scene.copy()
        mark = ImageDraw.Draw(panel)
        points = [xy(c) for c in path]
        mark.line(points, fill=ink, width=9, joint="curve")
        mark.line(points, fill=color, width=5, joint="curve")
        a, b = points[0]
        mark.ellipse((a - 7, b - 7, a + 7, b + 7), fill=color, outline=ink, width=2)
        a, b = points[-1]
        mark.rectangle((a - 7, b - 7, a + 7, b + 7), fill=color, outline=ink, width=2)
        canvas.paste(panel, (x, 151))
        d.text(
            (x, 513),
            f"{arrows} arrows   ·   {elapsed:.1f} s   ·   {charge} charge left",
            font=font(22, True),
            fill=ink,
        )
    canvas.save(HERE / "finish.png")


if __name__ == "__main__":
    render()
