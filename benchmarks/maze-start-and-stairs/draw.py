"""Draw the first held-out arrival from both games at the same game clock."""

import json
import sys
from pathlib import Path
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "maze-stair-arrivals"))
from check import Pictures, packed
from plot import font, panel


def draw():
    game = json.loads((HERE / "outcome.json").read_bytes())["games"]["september"]
    event = next(
        e
        for e in game["entrances"]
        if e.get("arrival") and any(c["same_start_jpeg"] for c in e["controls"])
    )
    trial = event["arrival"]
    control = next(c for c in event["controls"] if c["same_start_jpeg"])
    assert control["start"] == trial["start"] and control["arrival"] > trial["arrival"]
    clock = trial["arrival"]
    sheet = Image.new("RGB", (820, 395), "#101923")
    pen = ImageDraw.Draw(sheet)
    pen.text(
        (25, 15),
        f"At {clock / 20:.1f} seconds in the September maze",
        font=font(30, "bold"),
        fill="white",
    )
    pics = Pictures([], destination=HERE / "pictures")
    for side, label, x in (
        ("selected", "Previous notebook", 25),
        ("trial", "Staircase update", 433),
    ):
        rows = packed(HERE / "games" / f"september-{side}.json.gz")["turns"]
        row = rows[clock // 4 - 1]
        assert row["frame"] == clock
        pen.text((x, 76), label, font=font(20, "bold"), fill="#c6d4e2")
        panel(pen, sheet, row, x, 107, pics)
    pen.text(
        (25, 362),
        "Yellow marks the player. Blue marks the stairs.",
        font=font(17),
        fill="#d5e2eb",
    )
    sheet.save(HERE / "september.png", optimize=True)


if __name__ == "__main__":
    draw()
