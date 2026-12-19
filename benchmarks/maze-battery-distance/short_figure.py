"""Show the original game pictures at the two changed battery proposals."""

import gzip
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from short_pair import HERE, compare


def font(size, bold=False):
    names = (
        ("DejaVuSans-Bold.ttf", "Arial Bold.ttf")
        if bold
        else ("DejaVuSans.ttf", "Arial.ttf")
    )
    for name in names:
        for file in (name, str(Path("/System/Library/Fonts/Supplemental") / name)):
            try:
                return ImageFont.truetype(file, size)
            except OSError:
                continue
    return ImageFont.load_default(size=size)


def room_crop(image, center):
    w, h = image.size
    tile = min(w / 30, h / 22)
    left = (w - 30 * tile) / 2
    top = (h - 20 * tile) / 2
    x = max(0, min(22, center % 30 - 3))
    y = max(0, min(14, center // 30 - 3))
    region = tuple(
        round(v)
        for v in (
            left + x * tile,
            top + y * tile,
            left + (x + 8) * tile,
            top + (y + 6) * tile,
        )
    )
    return image.crop(region).resize((336, 252), Image.Resampling.NEAREST)


def build():
    report = compare()
    folder = HERE / "short-trial"
    with gzip.open(folder / "run.json.gz") as stream:
        rows = {r["frame"]: r for r in json.load(stream)["turns"]}
    offers = report["fallback_proposals"]
    image = Image.new("RGB", (18 + 354 * len(offers), 475), "#141d24")
    draw = ImageDraw.Draw(image)
    title = font(26, True)
    label = font(18, True)
    body = font(16)
    draw.text(
        (18, 15),
        "Two battery proposals. The same two arrows.",
        font=title,
        fill="#f5f3ed",
    )
    draw.text(
        (18, 56),
        "April practice   ·   Both frozen notebooks replayed on the trial’s actual inputs",
        font=body,
        fill="#b5ccca",
    )
    for i, event in enumerate(offers):
        row = rows[event["frame"]]
        hud = row["hud"]
        x = 18 + 354 * i
        draw.text(
            (x, 97),
            f"Floor {hud['floor']}    ·    {row['seconds']:.1f} s",
            font=label,
            fill="#efcc86",
        )
        with Image.open(folder / "pictures" / (row["image_sha256"] + ".jpg")) as source:
            image.paste(room_crop(source, row["maze_tiles"].index("@")), (x, 130))
        old = event["ordinary_fallback"].removeprefix("Arrow").lower()
        new = event["trial_fallback"].removeprefix("Arrow").lower()
        chosen = event["replayed"]["key"].removeprefix("Arrow").lower()
        draw.text(
            (x, 399),
            f"Battery planner changed {old} to {new}",
            font=body,
            fill="#d1dcdb",
        )
        draw.text(
            (x, 431), f"Both notebooks pressed {chosen}", font=label, fill="#a2d7ca"
        )
    image.save(HERE / "short-decisions.png")


if __name__ == "__main__":
    build()
