"""Show a photographed capture and the time-aligned one-minute practice outcomes."""

from argparse import ArgumentParser
from bisect import bisect_right
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont, ImageOps

HERE = Path(__file__).resolve().parent
FONTS = HERE.parents[2] / "site/fonts"


def read(p):
    return json.loads(p.read_bytes())


def track(folder):
    timeline = {}
    for entry in read(folder / "pictures.json"):
        for seconds, key in entry["recent"]:
            timeline[round(seconds * 20)] = key
    return folder, sorted(timeline), timeline


@lru_cache(maxsize=160)
def photo(folder, key):
    raw = (folder / "pictures" / (key + ".jpg")).read_bytes()
    assert sha256(raw).hexdigest() == key
    return Image.open(BytesIO(raw)).convert("RGB")


def snap(track, frame):
    folder, order, history = track
    n = order[max(0, bisect_right(order, frame) - 1)]
    return photo(folder, history[n])


def highlight(image, line, grid):
    x, y, pitch = grid
    marked = image.copy()
    draw = ImageDraw.Draw(marked)
    for label in line:
        c, r = ord(label[0]) - ord("a"), int(label[1]) - 1
        cx, cy = x + (c + 0.5) * pitch, y + (r + 0.5) * pitch
        rad = 0.41 * pitch
        draw.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), outline="#fabe47", width=5)
    return marked


def render(reference, trial, report, output, ending=None):
    left, right = track(reference), track(trial)
    row = read(report)
    ending_image = None
    if ending is not None:
        with Image.open(ending) as slide:
            ending_image = slide.convert("RGB")
        if ending_image.size != (1200, 750):
            raise ValueError("Unexpected ending slide dimensions")
    first = row["clicks"][0]
    line = first["lines"][0]
    grid = read(HERE / "judge-grids.json")["development"]
    initial = highlight(photo(trial, first["image"]), line, grid)
    confirmed = highlight(photo(trial, first["confirmed_image"]), line, grid)
    title = ImageFont.truetype(str(FONTS / "dm-sans-bold.ttf"), 39)
    label = ImageFont.truetype(str(FONTS / "dm-sans-bold.ttf"), 25)
    body = ImageFont.truetype(str(FONTS / "dm-sans.ttf"), 21)
    details = ImageFont.truetype(str(FONTS / "barlow-semibold.ttf"), 24)
    with subprocess.Popen(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            "1200x750",
            "-r",
            "10",
            "-i",
            "-",
            "-an",
            "-c:v",
            "libx264",
            "-crf",
            "19",
            "-preset",
            "fast",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            output,
        ],
        stdin=subprocess.PIPE,
    ) as enc:
        for tick in range(160):
            if tick >= 120 and ending_image is not None:
                enc.stdin.write(ending_image.tobytes())
                continue
            canvas = Image.new("RGB", (1200, 750), "#f5f4ea")
            draw = ImageDraw.Draw(canvas)
            draw.text((30, 18), "Reversi on a cropped board", font=title, fill="#142d25")
            if tick < 40:
                subtitle = (
                    "Only 49 square centers are visible. The three rings show a legal capture."
                )
                labels = (
                    f"Before the click  ·  {first['frame'] / 20:.2f} s",
                    f"After the click  ·  {first['confirmed_frame'] / 20:.2f} s",
                )
                pictures = initial, confirmed
                foot = (
                    "Empty square, white disc, black disc.",
                    "Black placed one disc and flipped one.",
                )
            else:
                frame = min(right[1][-1], (tick - 39) * 4) if tick < 120 else right[1][-1]
                subtitle = (
                    f"Same opening and same camera size.   2× replay  ·  {frame / 20:.1f} s"
                    if tick < 120
                    else f"Final camera frames  ·  {frame / 20:.1f} s"
                )
                labels = "Previous full-board reader", "Reader using visible capture lines"
                pictures = snap(left, frame), snap(right, frame)
                count = sum(
                    c["confirmed_frame"] is not None and c["confirmed_frame"] <= frame
                    for c in row["clicks"]
                )
                foot = (
                    "0 confirmed placements",
                    f"{count} confirmed placement" + ("" if count == 1 else "s"),
                )
            draw.text((30, 73), subtitle, font=body, fill="#395349")
            for i, (heading, picture, status) in enumerate(
                zip(labels, pictures, foot, strict=True)
            ):
                x = 30 + i * 590
                draw.text((x, 117), heading, font=label, fill="#142d25")
                draw.rectangle((x, 161, x + 548, 664), fill="#293a33")
                pic = ImageOps.contain(picture, (548, 503), Image.Resampling.LANCZOS)
                canvas.paste(pic, (x + (548 - pic.width) // 2, 161 + (503 - pic.height) // 2))
                draw.text((x, 685), status, font=details, fill="#142d25")
            enc.stdin.write(canvas.tobytes())
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError("Video encoding failed")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("reference", "trial", "report", "output"):
        cli.add_argument(arg, type=Path)
    cli.add_argument("--ending", type=Path)
    render(**vars(cli.parse_args()))
