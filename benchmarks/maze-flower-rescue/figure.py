"""Render a side-by-side replay from original July JPEGs matched to issued controls."""

import gzip
from hashlib import sha256
import json

from PIL import Image, ImageDraw, ImageFont

from live import HERE, REFERENCE, counters, read_picture


def turns(folder):
    with gzip.open(folder / "run.json.gz") as stream:
        return {r["frame"]: r for r in json.load(stream)["turns"]}


def picture(row, locations):
    digest = row["image_sha256"]
    filename = digest + ".jpg"
    path = next(
        (folder / filename for folder in locations if (folder / filename).is_file()),
        None,
    )
    if path is None:
        path = HERE / "floor-49-junction.jpg"
    assert sha256(path.read_bytes()).hexdigest() == digest
    with Image.open(path) as im:
        image = im.convert("RGB")
    assert counters(image) == row["hud"]
    thumb = image.resize((454, 284), Image.Resampling.LANCZOS)
    if row["hud"]["battery"] > 0:
        cells, _ = read_picture(path)
        player = cells.index("@")
        tile = min(image.width / 30, image.height / 22)
        cx = (
            ((image.width - 30 * tile) / 2 + (player % 30 + 0.5) * tile)
            * thumb.width
            / image.width
        )
        cy = (
            ((image.height - 20 * tile) / 2 + (player // 30 + 0.5) * tile)
            * thumb.height
            / image.height
        )
        ImageDraw.Draw(thumb).ellipse(
            (cx - 10, cy - 10, cx + 10, cy + 10), outline="#ffe172", width=2
        )
    return thumb


def endpoint(trace):
    if trace.get("next_floor"):
        return trace["next_floor"]["frame"]
    if trace.get("depletion"):
        return trace["depletion"]["frame"]
    if trace["meal"]:
        return trace["meal"]
    raise ValueError("The recorded crossing has no verified endpoint")


def display_frames(old, new):
    assert old["same_junction_jpeg"] and new["same_junction_jpeg"]
    a, b = old["junction"]["frame"], new["junction"]["frame"]
    last_old, last_new = endpoint(old) - a, endpoint(new) - b
    stop = max(last_old, last_new)
    offsets = sorted(set(range(0, stop + 1, 8)) | {last_old, last_new})
    return [(i, a + min(i, last_old), b + min(i, last_new)) for i in offsets]


def render():
    old = json.loads((HERE / "july-selected.json").read_bytes())["junctions"][0]
    new = next(
        t
        for t in json.loads((HERE / "july-live.json").read_bytes())["junctions"]
        if t["same_junction_jpeg"]
    )
    compared = (turns(REFERENCE), turns(HERE / "july"))
    locations = (
        tuple(
            [REFERENCE / "pictures", HERE / "selected-pictures", HERE / "july/pictures"]
        ),
        (HERE / "july/pictures",),
    )
    frames = display_frames(old, new)
    panels, durations = [], []
    title = ImageFont.load_default(size=25)
    sub = ImageFont.load_default(size=20)
    for index, (elapsed, left, right) in enumerate(frames):
        page = Image.new("RGB", (968, 448), "#182029")
        draw = ImageDraw.Draw(page)
        draw.text((16, 12), "The flower or the stairs?", font=title, fill="white")
        draw.text(
            (779, 18),
            f"{elapsed / 20:.1f} game seconds",
            font=ImageFont.load_default(size=17),
            fill="#c1cbd2",
        )
        for column, (rows, f, folders, trace, label) in enumerate(
            zip(
                compared,
                (left, right),
                locations,
                (old, new),
                ("Selected player", "Trial player"),
                strict=True,
            )
        ):
            row = rows[f]
            hud = row["hud"]
            image = picture(row, folders)
            x = 16 + column * 482
            page.paste(image, (x, 88))
            draw.text((x, 52), label, font=sub, fill="#94ddd1")
            if hud["battery"] == 0:
                action = "Depleted"
            elif f == endpoint(trace) and trace["next_floor"]:
                action = "Reached the stairs"
            elif row["tool"] == "press_key":
                action = "Press " + row["params"]["key"].removeprefix("Arrow").lower()
            else:
                action = "Wait"
            draw.text(
                (x, 374),
                f"Floor {hud['floor']}    Charge {hud['battery']}    Food {hud['nutrients']}",
                font=sub,
                fill="white",
            )
            draw.text((x, 410), action, font=sub, fill="#ffc165")
        panels.append(page)
        durations.append(
            50 * (frames[index + 1][0] - elapsed) if index + 1 < len(frames) else 1800
        )
    panels[0].save(
        HERE / "replay.gif",
        save_all=True,
        append_images=panels[1:],
        duration=durations,
        loop=0,
        disposal=2,
    )


if __name__ == "__main__":
    render()
