"""Draw the first seconds of the two recorded routes through the first shared battery fork."""

import gzip
import json
import sys
from hashlib import sha256
from itertools import groupby
from PIL import Image, ImageDraw

from score import HERE, PREVIOUS, observed_crossing, pickups, read_day, walk
from film import font


def read(p):
    with gzip.open(p / "run.json.gz") as f:
        return {r["frame"]: r for r in json.load(f)["turns"]}


def trace(rows, start, targets):
    seg = walk(rows, start)
    route = [r for r in seg if r["frame"] <= start + 64]
    assert route[-1]["frame"] == start + 64
    xy = [c for c, _ in groupby(r["maze_tiles"].index("@") for r in route)]
    times = [(hit["frame"] - start) / 20 for hit in pickups(seg, targets)]
    exit = observed_crossing(rows, start)
    return (
        xy,
        times,
        exit[-1]["hud"] if exit else None,
    )


def render(study=HERE):
    folder = study / "april"
    current = read(folder)
    base = read(PREVIOUS / "april-control-repeat")
    audit = read_day("april", folder)
    event = next(
        e
        for e in audit["redirects"]
        if e["selected_at_same_visit"]
        and e["original"]
        and base[e["selected_at_same_visit"]["parent_frame"]]["image_sha256"]
        == e["picture"]
    )
    f = event["frame"]
    prior = event["selected_at_same_visit"]["parent_frame"]
    targets = event["targets"]
    raw = folder / "pictures" / (event["picture"] + ".jpg")
    assert sha256(raw.read_bytes()).hexdigest() == current[f]["image_sha256"]
    paths = [trace(t, k, targets) for t, k in [(base, prior), (current, f)]]
    cells = [c for path, _, _ in paths for c in path] + targets
    W, H = 485, 330
    with Image.open(raw) as im:
        w, h = im.size
        cell = min(w / 30, h / 22)
        ox = (w - 30 * cell) / 2
        oy = (h - 20 * cell) / 2
        xs = [ox + (c % 30 + 0.5) * cell for c in cells]
        ys = [oy + (c // 30 + 0.5) * cell for c in cells]
        scale = max(
            (max(xs) - min(xs) + 3 * cell) / W, (max(ys) - min(ys) + 2.6 * cell) / H
        )
        left = max(0, min(w - scale * W, (max(xs) + min(xs) - scale * W) / 2))
        top = max(0, min(h - scale * H, (max(ys) + min(ys) - scale * H) / 2))
        scene = im.convert("RGB").resize(
            (W, H),
            Image.Resampling.LANCZOS,
            box=(left, top, left + W * scale, top + H * scale),
        )

    def pos(c):
        return (
            (ox + (c % 30 + 0.5) * cell - left) / scale,
            (oy + (c // 30 + 0.5) * cell - top) / scale,
        )

    ink = "#192e35"
    other = "#42606a"
    out = Image.new("RGB", (1060, 610), "#f6f5f0")
    d = ImageDraw.Draw(out)
    d.text(
        (29, 16),
        "Two batteries on the way to the stairs",
        font=font(36, True),
        fill=ink,
    )
    d.text(
        (30, 68),
        "First 3.2 seconds from the same game picture. Circles mark the start. Squares mark both batteries.",
        font=font(20),
        fill=other,
    )
    for x, title, color, (path, times, hud) in zip(
        (30, 545),
        (
            "Selected agent",
            "Corrected trial" if study.name == "both" else "First trial",
        ),
        ("#ffac83", "#68e0d9"),
        paths,
    ):
        d.text((x, 115), title, font=font(25, True), fill=ink)
        scene2 = scene.copy()
        mark = ImageDraw.Draw(scene2)
        pts = [pos(c) for c in path]
        if len(pts) > 1:
            mark.line(pts, fill=ink, width=9, joint="curve")
            mark.line(pts, fill=color, width=5, joint="curve")
        a, b = pts[0]
        mark.ellipse((a - 6, b - 6, a + 6, b + 6), fill=color, outline=ink, width=2)
        for q in targets:
            a, b = pos(q)
            rad = max(10, min(20, cell / scale * 0.40))
            mark.rectangle(
                (a - rad, b - rad, a + rad, b + rad), outline="white", width=2
            )
        out.paste(scene2, (x, 158))
        label = "No pickup from this pair"
        if len(times) == 2:
            label = f"Both batteries in {times[-1]:.1f} s"
        elif times:
            label = f"One battery after {times[0]:.1f} s"
        d.text((x, 510), label, font=font(24, True), fill=ink)
        result = (
            f"Next floor with {hud['battery']} charge and {hud['nutrients']} nutrients"
            if hud
            else "The next floor was not observed"
        )
        d.text((x, 554), result, font=font(19), fill=other)
    out.save(study / "battery-routes.png")


if __name__ == "__main__":
    render(HERE / "both" if "--both" in sys.argv else HERE)
