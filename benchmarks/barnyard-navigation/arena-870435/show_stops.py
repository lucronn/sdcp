"""Put each closest recorded return next to the starting and final game pictures."""

from io import BytesIO
import json
import tarfile

from PIL import Image, ImageDraw, ImageFont
from check import HERE, shared


def offset_text(amount):
    direction = "right" if amount > 0 else "left"
    return f"{abs(amount)} px {direction}" if amount else "At the starting mark"


def render():
    frames, images = shared["read"](HERE / "spectator.tar.xz")
    results = json.loads((HERE / "results.json").read_bytes())
    stops = json.loads((HERE / "stop-windows.json").read_bytes())
    sheet = Image.new("RGB", (928, 521), "#182028")
    draw = ImageDraw.Draw(sheet)
    white, gold = "#edf2f1", "#ffd06b"
    heading = ImageFont.load_default(size=25)
    label = ImageFont.load_default(size=17)
    small = ImageFont.load_default(size=15)
    draw.text(
        (15, 9),
        "Magadeath   /   Two attempts to stop on the mark",
        font=heading,
        fill=white,
    )
    draw.text(
        (15, 45),
        "Gold line = starting position     White dot = stripe on the crate",
        font=small,
        fill=white,
    )
    columns = (137, 402, 667)
    for x, title in zip(
        columns,
        ("Before the step", "Closest recorded return", "Final position"),
        strict=True,
    ):
        draw.text((x, 77), title, font=label, fill=white)
    with tarfile.open(HERE / "originals.tar.gz") as tape:
        for r, (name, title) in enumerate(
            (("step-left", "Stepped left"), ("step-right", "Stepped right"))
        ):
            report = stops[name]
            source = json.load(tape.extractfile("evidence/" + name + ".json"))
            x, y, w, h = source["bounds"]
            ref_y = source["reference_top_left"][1] + 18
            goal = report["target_x"]
            y0 = 106 + r * 203
            draw.text((15, y0 + 72), title, font=label, fill=white)
            start = results["moves"][name]["spectator_frames"][1]
            for left, (index, delta) in zip(
                columns,
                (
                    (start, 0),
                    (report["closest"]["index"], report["closest"]["offset_px"]),
                    (report["final"]["index"], report["final"]["offset_px"]),
                ),
                strict=True,
            ):
                with Image.open(BytesIO(images[frames[index]["picture"]])) as im:
                    photo = im.crop((x, y - 80, x + w, y - 80 + h)).convert("RGB")
                p = ImageDraw.Draw(photo)
                p.line((goal, ref_y - 24, goal, ref_y + 21), fill="#191d22", width=4)
                p.line((goal, ref_y - 24, goal, ref_y + 21), fill=gold, width=2)
                at = goal + delta
                p.ellipse(
                    (at - 4, ref_y - 4, at + 4, ref_y + 4),
                    fill=white,
                    outline="#182028",
                    width=2,
                )
                sheet.paste(photo, (left, y0))
                draw.text(
                    (left, y0 + h + 6), offset_text(delta), font=label, fill=white
                )
    sheet.save(HERE / "stop-windows.png")


if __name__ == "__main__":
    render()
