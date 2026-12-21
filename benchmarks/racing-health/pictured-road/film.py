"""Render the two held-back games at their original 20 Hz observation cadence."""

import argparse
from functools import lru_cache
from io import BytesIO
import json
from pathlib import Path
import subprocess
import tarfile

from PIL import Image, ImageDraw, ImageFont
from results import HERE, field_bounds, read

FONTS = HERE.parents[2] / "site/fonts"
INK = "#f1f5f9"
MUTED = "#a8b6c9"


def font(size, bold=False):
    return ImageFont.truetype(str(FONTS / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size)


def stream(folder):
    with tarfile.open(folder / "game.tar.gz") as archive:
        packets = json.load(archive.extractfile("pictures.json"))
        frames = {round(t * 20): key for row in packets for t, key in row["recent"]}
        images = {m.name[9:-4]: archive.extractfile(m).read() for m in archive
                  if m.name.startswith("pictures/") and m.name.endswith(".jpg")}
        bounds = field_bounds(BytesIO(images[frames[1]]))
        rows = [json.loads(r) for r in archive.extractfile("turns.jsonl")]
    best, highs = 0, {}
    for row in rows:
        if row["race_score"] is not None:
            best = max(best, row["race_score"])
        highs[row["frame"]] = best

    @lru_cache(maxsize=30)
    def board(key):
        with Image.open(BytesIO(images[key])) as pic:
            return pic.convert("RGB").crop(bounds).resize((434, 434), Image.Resampling.LANCZOS)

    def at(frame):
        return board(frames[frame]), highs.get(frame // 4 * 4, 0)
    return at


def render(destination):
    scores = read(HERE / "results.json")
    streams = [stream(HERE / ("B-" + role)) for role in ("installed", "trial")]
    base = Image.new("RGB", (1280, 720), "#142131")
    face = ImageDraw.Draw(base)
    face.text((48, 26), "Can it drive when the race instructions change?", fill=INK, font=font(40, True))
    face.text((50, 86), "Same course and controls. Both players get the new wording and an 800 × 720 game window.",
              fill=MUTED, font=font(21))
    for x, label in ((44, "Original player"), (651, "Revised player")):
        face.rounded_rectangle((x, 140, x + 585, 665), radius=18, fill="#213043")
        face.text((x + 23, 154), label, fill=INK, font=font(28, True))
    face.text((50, 680), "Organizer practice  ·  original game pictures  ·  normal speed", font=font(18), fill=MUTED)
    score_font, time_font = font(23, True), font(18)
    proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                             "-s", "1280x720", "-r", "20", "-i", "-", "-an", "-c:v", "libx264",
                             "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                             str(destination)], stdin=subprocess.PIPE)
    try:
        for frame in range(1, 597):
            image = base.copy()
            draw = ImageDraw.Draw(image)
            for x, at in zip((44, 651), streams, strict=True):
                board, high = at(frame)
                image.paste(board, (x + 76, 211))
                draw.text((x + 561, 165), f"Best  {high}", anchor="ra", font=score_font, fill="#fcdb9a")
            draw.text((1229, 680), f"{frame/20:04.1f} s", anchor="ra", font=time_font, fill=MUTED)
            proc.stdin.write(image.tobytes())
        assert [at(596)[1] for at in streams] == [scores["B"][k]["peak"] for k in ("installed", "trial")]
    finally:
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("FFmpeg did not finish the replay")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    render(parser.parse_args().destination)
