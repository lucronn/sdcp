"""Render a 16-second comparison from the original, timestamped game pictures."""

import argparse
import json
import subprocess
import tarfile
from contextlib import contextmanager
from functools import lru_cache
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FONTS = HERE.parents[1] / "site/fonts"
DARK, PAPER, DIM, GOLD, MINT = "#11272b", "#fff7e5", "#bdd0d0", "#ffd486", "#83e2ce"


@lru_cache(maxsize=12)
def font(size, bold=False):
    return ImageFont.truetype(
        str(FONTS / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size
    )


def selected_images(archive, requested, *, decisions_only=False):
    with tarfile.open(archive) as source:
        samples = json.load(source.extractfile("pictures.json"))
        frame_hashes = {}
        for sample in samples:
            if not decisions_only:
                for elapsed, key in sample["recent"]:
                    frame_hashes[round(elapsed * 20)] = key
            frame_hashes[sample["frame"]] = sample["image"]
        assert all(t in frame_hashes for t in requested)
        hashes = {frame_hashes[t] for t in requested}
        shots = {}
        for item in source:
            key = Path(item.name).stem
            if item.name.startswith("pictures/") and key in hashes:
                with Image.open(BytesIO(source.extractfile(item).read())) as im:
                    assert im.size == (840, 850)
                    # Heading, score and every cell, with the original game's colors.
                    shots[key] = im.crop((153, 78, 686, 783)).resize(
                        (381, 504), Image.Resampling.LANCZOS
                    )
        return {t: shots[frame_hashes[t]] for t in requested}


def canvas(title, subtitle, left, right):
    im = Image.new("RGB", (1280, 720), DARK)
    draw = ImageDraw.Draw(im)
    draw.text((42, 18), title, font=font(43, True), fill=PAPER)
    draw.text((44, 79), subtitle, font=font(24), fill=DIM)
    draw.text((130, 123), left, font=font(26, True), fill=GOLD)
    draw.text((756, 123), right, font=font(26, True), fill=MINT)
    return im


@contextmanager
def video_writer(output):
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1280x720",
        "-r",
        "20",
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "20",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(output),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        yield proc.stdin
    finally:
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("ffmpeg failed")


def render(control, recovery, output):
    result = json.loads((HERE / "comparison.json").read_bytes())
    base = result["installed"]
    trial = result["recovery"]
    common_last = result["last_shared_frame"]
    later_start = result["film_later_start"]
    clips = [
        (
            "Same game, same opening",
            "Both notebooks see the game through the contest gateway.",
            list(range(4, 64)),
        ),
        (
            "One board, two answers",
            "The same recorded pictures go through both readers. At 1:11.2 the repair confirms all 16 tiles.",
            [1424] * 80,
        ),
        (
            "Back in live play",
            "Two fresh runs on the same clock. The left board still shows 1,872 points.",
            list(range(later_start, later_start + 100)),
        ),
        (
            "The six-minute score",
            "Final pictures from the two independent runs on the same seed.",
            [common_last] * 80,
        ),
    ]
    required = {t for _, _, frames in clips for t in frames}
    left, right = (
        selected_images(control, required),
        selected_images(recovery, required - {1424}),
    )
    with video_writer(output) as stream:
        for i, (title, subtitle, frames) in enumerate(clips):
            labels = (
                ("Installed", "Keeps the last confirmed grid")
                if i != 3
                else (
                    f"Installed   {base['score']:,} points",
                    f"Grid recovery   {trial['score']:,} points",
                )
            )
            if i == 1:
                labels = ("Installed   waits", "Grid recovery   presses Left")
            bg = canvas(title, subtitle, *labels)
            for t in frames:
                frame = bg.copy()
                frame.paste(left[t], (141, 166))
                frame.paste(left[t] if i == 1 else right[t], (760, 166))
                seconds = t / 20
                caption = f"{int(seconds) // 60}:{seconds % 60:04.1f} game time"
                ImageDraw.Draw(frame).text(
                    (640, 687), caption, font=font(19), fill=DIM, anchor="mm"
                )
                stream.write(frame.tobytes())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("control", "recovery", "output"):
        parser.add_argument(name, type=Path)
    render(**vars(parser.parse_args()))
