"""Render both original Hard-mode cameras on their shared game clock."""
from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

FONTS = Path(__file__).resolve().parents[4] / "site/fonts"
INK = "#18342e"
PAPER = "#f5f4ee"
GREEN = "#14674f"


@lru_cache(maxsize=12)
def font(size, bold=False):
    name = "dm-sans-bold.ttf" if bold else "dm-sans.ttf"
    return ImageFont.truetype(str(FONTS / name), size)


@lru_cache(maxsize=220)
def picture(path):
    if sha256(path.read_bytes()).hexdigest() != path.stem:
        raise ValueError(f"Original camera differs at {path.name}")
    with Image.open(path) as im:
        return im.convert("RGB").resize((536, 348), Image.Resampling.LANCZOS)


def render(games, score, movie):
    data = json.loads(score.read_bytes())["games"]["hard"]
    columns = []
    for role, title in (("selected", "Previous contest download"), ("trial", "Memory reader restored")):
        row = data[role]
        if row["decisions"] != 149 or row["photos"] != 596 or row["rounds"] is None:
            raise ValueError("The comparison needs both complete, scored cameras")
        directory = games / ("hard-" + role)
        packets = json.loads((directory / "pictures.json").read_bytes())
        frames = {round(t * 20): k for pkt in packets for t, k in pkt["recent"]}
        clicks = [a for a in row["camera"]["actions"] if a["tool"] == "click"]
        levels = [turn["last"] for turn in row["camera"]["rounds"] if turn["completed"]]
        columns.append((title, directory / "pictures", frames, levels, clicks))
    if data["selected"]["opening"] != data["trial"]["opening"]:
        raise ValueError("Opening pictures differ")
    movie.parent.mkdir(parents=True, exist_ok=True)
    command = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1120x616",
               "-r", "40", "-i", "-", "-an", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p",
               "-movflags", "+faststart", str(movie)]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for tick in range(1, 597):
            canvas = Image.new("RGB", (1120, 616), PAPER)
            draw = ImageDraw.Draw(canvas)
            draw.text((18, 12), "Can the contest player start Simon?", font=font(35, True), fill=INK)
            draw.text((20, 61), f"Hard mode  ·  {tick / 20:04.1f} game seconds  ·  2× replay",
                      font=font(20), fill=INK)
            for index, (title, pics, frames, levels, clicks) in enumerate(columns):
                x = 16 + 552 * index
                draw.text((x + 4, 105), title, font=font(24, True), fill=INK)
                canvas.paste(picture(pics / (frames[tick] + ".jpg")), (x, 148))
                confirmed = sum(end < tick for end in levels)
                draw.text((x + 3, 510), f"{confirmed} completed rounds", font=font(29, True),
                          fill=GREEN if index else INK)
                counts = sum(a["requested"] <= tick for a in clicks)
                draw.text((x + 4, 562), f"{counts} click" + ("" if counts == 1 else "s") + " requested",
                          font=font(20), fill=INK)
            encoder.stdin.write(canvas.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("The video encoder failed")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("games", "score", "movie"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    render(args.games, args.score, args.movie)
