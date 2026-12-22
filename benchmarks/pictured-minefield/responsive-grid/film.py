"""Render two registered native camera pairs at the same game time."""

from argparse import ArgumentParser
from functools import lru_cache
from io import BytesIO
import json
from pathlib import Path
import subprocess
import tarfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from referee import opening_bounds, read, tiles


def font(size):
    for name in ("DejaVuSans.ttf", "/System/Library/Fonts/Supplemental/Arial.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


class Camera:
    def __init__(self, folder, *, extra_headings=()):
        with tarfile.open(folder / "game.tar.gz") as archive:
            packets = json.load(archive.extractfile("pictures.json"))
            self.clock = {round(t * 20): key for p in packets for t, key in p["recent"]}
            self.pictures = {
                k: archive.extractfile("pictures/" + k + ".jpg").read()
                for k in set(self.clock.values())
            }
            self.first = packets[0]["image"]
        scored = read(folder, extra_headings=extra_headings)
        self.cutoff = scored["scored_at_frame"]
        self.ending = next((h for h in ("loss", "unrecognized") if h in scored["headings"]), None)
        self.open_before_end = scored["final_open"]
        first = self.image(self.first)
        self.bounds = opening_bounds(np.asarray(first, dtype=np.int16))
        xs, ys = self.bounds
        self.box = (
            max(0, xs[0] - 10),
            max(0, ys[0] - 64),
            min(first.width, xs[-1] + 10),
            min(first.height, ys[-1] + 72),
        )

    @lru_cache(maxsize=32)
    def image(self, key):
        return Image.open(BytesIO(self.pictures[key])).convert("RGB")

    @lru_cache(maxsize=None)
    def score(self, key):
        board = tiles(np.asarray(self.image(key), dtype=np.int16), *self.bounds)
        return None if "unknown" in board else board.count("open")


def render(cameras, chapters, target, *, caption_for=None):
    width, height = 1000, 686
    face = font(32)
    caption = font(22)
    small = font(18)
    proc = subprocess.Popen(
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
            f"{width}x{height}",
            "-r",
            "5",
            "-i",
            "-",
            "-an",
            "-c:v",
            "libx264",
            "-threads",
            "1",
            "-crf",
            "18",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(target),
        ],
        stdin=subprocess.PIPE,
    )
    try:
        for case, first_frame, last_frame in chapters:
            for tick in range(first_frame, last_frame + 1, 4):
                picture = Image.new("RGB", (width, height), "#111a23")
                draw = ImageDraw.Draw(picture)
                size = cameras[case][0].image(cameras[case][0].first).width
                draw.text(
                    (26, 19),
                    f"Minesweeper on a {size}-pixel screen",
                    font=face,
                    fill="white",
                )
                draw.text(
                    (27, 65),
                    f"Same board and clock     •     {tick / 20:.1f} game seconds",
                    font=small,
                    fill="#bac8d1",
                )
                for column, (label, camera) in enumerate(
                    zip(("Released player", "Candidate"), cameras[case], strict=True)
                ):
                    key = camera.clock[tick]
                    x = 26 + column * 492
                    draw.text(
                        (x, 107),
                        label,
                        font=caption,
                        fill="#dce6ef" if column == 0 else "#94e7b1",
                    )
                    shot = camera.image(key).crop(camera.box)
                    scale = min(458 / shot.width, 446 / shot.height)
                    size = (round(shot.width * scale), round(shot.height * scale))
                    shot = shot.resize(size, Image.Resampling.LANCZOS)
                    picture.paste(
                        shot, (x + (458 - size[0]) // 2, 153 + (446 - size[1]) // 2)
                    )
                    if caption_for is not None:
                        caption_text = caption_for(camera, tick, key)
                    elif camera.ending and tick > camera.cutoff:
                        result = "Game over" if camera.ending == "loss" else "Unclassified ending"
                        caption_text = f"{result} · {camera.open_before_end} safe squares opened"
                    else:
                        score = camera.score(key)
                        caption_text = f"{score} of 80 safe squares open" if score is not None else "Board changing"
                    draw.text(
                        (x, 620),
                        caption_text,
                        font=caption,
                        fill="white",
                    )
                proc.stdin.write(picture.tobytes())
    finally:
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("FFmpeg did not finish the comparison")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("captures", type=Path)
    cli.add_argument(
        "chapters",
        type=Path,
        help="List of [case,first frame,last frame] at 20 game frames per second",
    )
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    chapters = json.loads(args.chapters.read_bytes())
    cameras = {
        case: [Camera(args.captures / case / role) for role in ("release", "trial")]
        for case in {c[0] for c in chapters}
    }
    render(cameras, chapters, args.output)
