"""Show an original warehouse camera and the exact wall samples used for registration."""

from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
import json
from math import floor
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

HERE = Path(__file__).resolve().parent
FONTS = HERE.parents[2] / "site/fonts"
WIDTH, HEIGHT, FPS = 1140, 650, 20
PAPER, INK, MUTED, TEAL, LINE = "#f8f6ed", "#17312d", "#435e54", "#00664e", "#c5d1c8"


@lru_cache(maxsize=12)
def font(size, bold=False):
    return ImageFont.truetype(
        str(FONTS / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size
    )


@lru_cache(maxsize=40)
def panels(path):
    assert sha256(path.read_bytes()).hexdigest() == path.stem
    with Image.open(path) as im:
        left = ImageOps.contain(
            im.convert("RGB"), (518, 318), method=Image.Resampling.LANCZOS
        )
    with Image.open(path) as im:
        im.draft("RGB", (im.width // 2, im.height // 2))
        pixels = np.asarray(im.convert("RGB")).astype(np.int16)
    r, g, b = pixels.transpose(2, 0, 1)
    gray = (r > 105) & (r < 166) & (abs(r - g) < 7) & (abs(g - b) < 7)
    mask = np.zeros_like(pixels, dtype=np.uint8)
    mask[:] = (15, 34, 31)
    mask[::4][gray[::4]] = (106, 219, 169)
    mask[:, ::4][gray[:, ::4]] = (250, 204, 104)
    right = ImageOps.contain(
        Image.fromarray(mask), (518, 318), method=Image.Resampling.NEAREST
    )
    return left, right


def render(original, timing, dest):
    data = json.loads(timing.read_bytes())
    old, new = (data["receipts"][r] for r in ("previous", "trial"))
    rows = {}
    before = after = 0
    for (f, k, a), (f2, k2, b) in zip(old, new, strict=True):
        assert (f, k) == (f2, k2)
        before += a
        after += b
        rows[f] = (k, before, after)
    assert data["axes"] == dict(previous=before, trial=after)
    dest.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-s",
        f"{WIDTH}x{HEIGHT}",
        "-pix_fmt",
        "rgb24",
        "-r",
        str(FPS),
        "-i",
        "pipe:0",
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(dest),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for i in range(16 * FPS):
            seconds = i / FPS
            canvas = Image.new("RGB", (WIDTH, HEIGHT), PAPER)
            pen = ImageDraw.Draw(canvas)
            if seconds < 12:
                tick = min(100, max(1, floor((seconds - 0.8) * 10) + 1))
                key, old_count, new_count = rows[tick]
                pen.text(
                    (25, 18),
                    "The crate moved. Did the walls?",
                    fill=INK,
                    font=font(43, True),
                )
                pen.text(
                    (27, 86),
                    f"Mac game camera   ·   {tick / 20:.2f} s   ·   playback at half speed",
                    fill=MUTED,
                    font=font(23),
                )
                for j, (name, tile) in enumerate(
                    zip(
                        (
                            "Original game picture",
                            "Pixels classified as walls on the scanlines",
                        ),
                        panels(original / "pictures" / (key + ".jpg")),
                    )
                ):
                    x = 27 + j * 552
                    pen.text((x, 150), name, fill=INK, font=font(24, True))
                    pen.rectangle((x, 200, x + 525, 526), fill="#0f221f")
                    canvas.paste(
                        tile,
                        (x + (525 - tile.width) // 2, 200 + (326 - tile.height) // 2),
                    )
                pen.text(
                    (27, 548),
                    f"Old reader   ·   {old_count} axis measurements",
                    fill=INK,
                    font=font(25, True),
                )
                pen.text(
                    (579, 548),
                    f"Revised reader   ·   {new_count} axis measurements",
                    fill=TEAL,
                    font=font(25, True),
                )
                pen.text(
                    (28, 606),
                    "Each changed picture still supplies the current crate, goal and player positions.",
                    fill=MUTED,
                    font=font(22),
                )
            else:
                pen.text(
                    (31, 32),
                    "Same four crates. Same final push.",
                    fill=INK,
                    font=font(44, True),
                )
                pen.text(
                    (34, 115),
                    "Player CPU through the pictured win, including the opening and the move search.",
                    fill=MUTED,
                    font=font(24),
                )
                previous = data["median_ms"]["previous"]["active"]
                for j, role in enumerate(("previous", "trial")):
                    ms = data["median_ms"][role]["active"]
                    y = 220 + j * 122
                    pen.text(
                        (36, y),
                        ("Earlier reader", "Revised reader")[j],
                        fill=INK,
                        font=font(30, True),
                    )
                    pen.text(
                        (1096, y),
                        f"{ms:.1f} ms",
                        fill=INK,
                        font=font(32, True),
                        anchor="ra",
                    )
                    pen.rounded_rectangle(
                        (36, y + 53, 36 + round(1060 * ms / previous), y + 78),
                        radius=5,
                        fill=(MUTED, TEAL)[j],
                    )
                pen.text(
                    (35, 520),
                    f"{before} grid-axis measurements became {after}. All 149 decisions matched.",
                    fill=TEAL,
                    font=font(28, True),
                )
                pen.text(
                    (35, 578),
                    "Seven alternating pairs on the same recorded Mac game.",
                    fill=MUTED,
                    font=font(23),
                )
            proc.stdin.write(canvas.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("ffmpeg failed")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("original", "timing", "output"):
        cli.add_argument(name, type=Path)
    a = cli.parse_args()
    render(a.original, a.timing, a.output)
