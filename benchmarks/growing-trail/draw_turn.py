"""Magnify the three original pictures around the first accepted turn."""

from io import BytesIO
import json

from PIL import Image, ImageDraw, ImageFont

from measure_trail import HERE, contents
from turns import measure, trace


def draw():
    files = contents(HERE / "games/trial-a.tar.xz")
    first = measure(files)["examples"][0]
    pictures = trace(files)
    info = json.loads(files["pictures.json"])[0]["info"]
    x0, y0 = (info["width"] - 400) // 2, (info["height"] - 400) // 2
    start = first["start"]
    left, top = x0 + 16 * (start[0] - 5), y0 + 16 * (start[1] - 3)
    frames = (
        first["frame"],
        first["straight_cells"][0]["frame"],
        first["effect_frame"],
    )
    assert len(first["straight_cells"]) == 1 and first["wanted"] == "ArrowDown"
    canvas = Image.new("RGB", (970, 334), "#142025")
    pen = ImageDraw.Draw(canvas)
    title, label, small = (ImageFont.load_default(size=n) for n in (25, 19, 16))
    pen.text((16, 11), "When did the turn reach the screen?", fill="white", font=title)
    for i, (frame, name) in enumerate(
        zip(
            frames,
            ("Press Down", "One more square right", "First step down"),
            strict=True,
        )
    ):
        x = 16 + 315 * i
        head, _, _, key = pictures[frame]
        with Image.open(BytesIO(files["pictures/" + key + ".jpg"])) as im:
            panel = im.crop((left, top, left + 150, top + 90)).resize(
                (300, 180), Image.Resampling.NEAREST
            )
        outline = ImageDraw.Draw(panel)
        hx, hy = (x0 + 16 * head[0] - left) * 2, (y0 + 16 * head[1] - top) * 2
        outline.rectangle(
            (hx - 2, hy - 2, hx + 31, hy + 31), outline="#f9ce54", width=2
        )
        canvas.paste(panel, (x, 77))
        pen.text((x, 53), name, fill="#f1f3ed", font=label)
        pen.text((x, 263), f"{frame / 20:.2f} game seconds", fill="#c1d4d0", font=small)
    pen.text(
        (16, 300),
        f"The gateway accepted Down at {first['run_frame'] / 20:.2f} seconds. Yellow outlines the head.",
        fill="#f1f3ed",
        font=small,
    )
    canvas.save(HERE / "first-turn.png")


if __name__ == "__main__":
    draw()
