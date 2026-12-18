"""Show both organizer games at the first different decision and at the early landing."""

from pathlib import Path
import json
import sys

from PIL import Image, ImageDraw, ImageFont
from matplotlib import font_manager

from check import BASE, HERE, Pictures, packed


def font(size, weight="normal"):
    prop = font_manager.FontProperties(family="DejaVu Sans", weight=weight)
    return ImageFont.truetype(font_manager.findfont(prop), size)


def panel(draw, sheet, row, x, y, pictures):
    pictures.get(row["image_sha256"])
    with Image.open(pictures.files[row["image_sha256"]]) as image:
        image = image.convert("RGB")
        h, w = image.height, image.width
        tile = min(w / 30, h / 22)
        left, top = (w - 30 * tile) / 2, (h - 20 * tile) / 2
        player, stairs = row["raw"].index("@"), row["raw"].index(">")
        column = min(15, max(0, player % 30 - 7))
        line = min(11, max(0, player // 30 - 4))
        grid = image.resize(
            (360, 216),
            Image.Resampling.LANCZOS,
            box=(
                left + column * tile,
                top + line * tile,
                left + (column + 15) * tile,
                top + (line + 9) * tile,
            ),
        )
    outline = ImageDraw.Draw(grid)
    for index, color in ((player, "#ffd95a"), (stairs, "#81d3ff")):
        px, py = (index % 30 - column) * 24, (index // 30 - line) * 24
        if 0 <= px < 360 and 0 <= py < 216:
            outline.rectangle(
                (px + 1, py + 1, px + 22, py + 22), outline=color, width=2
            )
    sheet.paste(grid, (x, y))
    hud = row["hud"]
    footer = (
        f"Floor {hud['floor']}     Charge {hud['battery']}     Food {hud['nutrients']}"
    )
    draw.text((x + 12, y + 222), footer, font=font(17), fill="#e4e9f4")


def main(results):
    result = json.loads(results.read_bytes())
    mar = result["games"]["march"]
    entry = next(
        t
        for t in mar["entrances"]
        if t.get("seconds_saved", 0) > 0
        and any(r["same_start_jpeg"] for r in t["controls"])
    )
    control = next(r for r in entry["controls"] if r["same_start_jpeg"])
    candidate = entry["arrival"]
    span = candidate["duration_frames"]
    pictures = Pictures([])
    old = packed(BASE / "march.json.gz")["turns"]
    trial = packed(HERE / "march-trial.json.gz")["turns"]
    sheet = Image.new("RGB", (960, 672), "#111823")
    draw = ImageDraw.Draw(sheet)
    draw.text(
        (26, 20),
        "One turn earlier onto the stairs",
        font=font(33, "bold"),
        fill="white",
    )
    draw.text(
        (27, 68),
        "Same starting picture. Yellow marks the player. Blue marks the stairs.",
        font=font(21),
        fill="#c6d1e0",
    )
    draw.text(
        (198, 112), "At the second decision", font=font(18, "bold"), fill="#9ccff0"
    )
    draw.text(
        (582, 112),
        f"{span / 20:.1f} s after the first arrow",
        font=font(18, "bold"),
        fill="#9ccff0",
    )
    for j, (label, rows, rec) in enumerate(
        [("Previous", old, control), ("Stair trial", trial, candidate)]
    ):
        y = 148 + 252 * j
        start = rec["start"] // 4 - 1
        draw.text((26, y + 75), label, font=font(24, "bold"), fill="white")
        draw.text(
            (26, y + 111),
            "Wait"
            if rows[start + 1]["tool"] == "skip"
            else rows[start + 1]["params"]["key"].replace("Arrow", ""),
            font=font(18),
            fill="#e3bf79",
        )
        draw.text(
            (26, y + 142),
            f"Arrives +{rec['duration_frames'] / 20:.1f} s",
            font=font(14),
            fill="#c6d1e0",
        )
        panel(draw, sheet, rows[start + 1], 187, y, pictures)
        panel(draw, sheet, rows[start + span // 4], 574, y, pictures)
    sheet.save(HERE / "stairs.png", optimize=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) == 2 else HERE / "results.json")
