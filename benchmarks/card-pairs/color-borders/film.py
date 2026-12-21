"""Render the five border searches from their original competition packets."""
import argparse
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from statistics import median
import subprocess

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps


SIZE = (1280, 720)
PAPER, INK, SECONDARY, GREEN = "#f4f2ea", "#162b29", "#415754", "#117260"


@lru_cache(maxsize=12)
def font(folder, size, bold=False):
    return ImageFont.truetype(str(folder / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size,
                              layout_engine=ImageFont.Layout.BASIC)


def label(draw, fonts, at, content, size, color=INK, bold=False):
    draw.text(at, content, font=font(fonts, size, bold), fill=color, anchor="lt")


def camera(study, fonts, row):
    raw = (study / "views" / f"frame-{row['frame']}.jpg").read_bytes()
    assert sha256(raw).hexdigest() == row["source"]
    with Image.open(BytesIO(raw)) as image:
        size = (row["width"], row["height"])
        image.draft("RGB", size)
        thumb = image.convert("RGB").resize(size, Image.Resampling.BILINEAR)
    ranges = [ImageChops.subtract(c.filter(ImageFilter.MaxFilter(3)), c.filter(ImageFilter.MinFilter(3)))
              for c in thumb.split()]
    outline = ImageChops.lighter(ImageChops.lighter(ranges[0], ranges[1]), ranges[2])
    assert sha256(outline.tobytes()).hexdigest() == row["outline"]
    canvas = Image.new("RGB", SIZE, PAPER)
    draw = ImageDraw.Draw(canvas)
    label(draw, fonts, (48, 38), "Finding the card borders", 54, bold=True)
    label(draw, fonts, (50, 108), "Five actual searches from the first 3.2 seconds of a memory game", 26, SECONDARY)
    for x, picture, title in ((48, thumb, "Game picture"), (656, outline.convert("RGB"), "Borders from both readers")):
        label(draw, fonts, (x, 177), title, 28, bold=True)
        box = (x, 224, x + 575, 625)
        draw.rectangle(box, fill="#162520")
        fitted = ImageOps.contain(picture, (575, 401), Image.Resampling.NEAREST)
        canvas.paste(fitted, (x + (575-fitted.width)//2, 224 + (401-fitted.height)//2))
    label(draw, fonts, (49, 656), f"Game time {row['seconds']:.1f} s", 24, SECONDARY)
    label(draw, fonts, (656, 656), "Every output pixel matched.", 24, GREEN, True)
    return canvas


def results(study, fonts):
    data = json.loads((study / "measurements.json").read_bytes())["games"]
    canvas = Image.new("RGB", SIZE, PAPER)
    d = ImageDraw.Draw(canvas)
    label(d, fonts, (50, 47), "Time saved choosing the same moves", 58, bold=True)
    label(d, fonts, (53, 135), "Complete decisions on three one-minute card games", 30, SECONDARY)
    rows = (("First shuffle", "deck-known-final"), ("Second shuffle", "deck-fresh-final"),
            ("Smaller window", "smaller-candidate"))
    for i, (title, key) in enumerate(rows):
        top = 238 + i * 93
        pairs = data[key]["paired_cpu_ms"]
        saving = 100 * median(1 - p["candidate"] / p["parent"] for p in pairs)
        label(d, fonts, (54, top), title, 31, bold=True)
        d.rounded_rectangle((385, top + 4, 385 + round(saving*11), top + 31), radius=6, fill=GREEN)
        label(d, fonts, (960, top-2), f"{saving:.0f}% less", 36, GREEN, True)
    d.line((50, 523, 1228, 523), fill="#afc2ba", width=2)
    label(d, fonts, (52, 557), "Median of five paired trials per game.", 27)
    slower = sum(p["candidate"] > p["parent"] for p in data["smaller-candidate"]["paired_cpu_ms"])
    label(d, fonts, (52, 608), f"The smaller window ran slower in {slower} of five trials.", 26, SECONDARY)
    return canvas


def render(study, fonts, output):
    scans = json.loads((study / "views/scans.json").read_bytes())
    with subprocess.Popen([
        "ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pixel_format", "rgb24", "-video_size", "1280x720",
        "-framerate", "10", "-i", "-", "-an", "-c:v", "libx264", "-preset", "medium", "-pix_fmt", "yuv420p",
        "-crf", "17", "-movflags", "+faststart", str(output)], stdin=subprocess.PIPE) as enc:
        for image, count in [(camera(study, fonts, r), 15) for r in scans] + [(results(study, fonts), 65)]:
            raw = image.tobytes()
            for _ in range(count):
                enc.stdin.write(raw)
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError("FFmpeg could not finish the comparison")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", type=Path)
    parser.add_argument("fonts", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    render(args.study, args.fonts, args.output)
