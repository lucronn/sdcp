"""Show the same eight seconds of September practice in the two original games."""

import argparse
import json
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent


def pictures(path):
    packets = json.loads((path / "pictures.json").read_bytes())
    return {
        round(t * 20): path / "pictures" / (key + ".jpg")
        for packet in packets
        for t, key in packet["recent"]
    }


def font(size, bold=False):
    linux = Path("/usr/share/fonts/truetype/dejavu")
    mac = Path("/System/Library/Fonts/Supplemental")
    return ImageFont.truetype(
        str(
            next(
                p
                for p in (
                    linux / ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"),
                    mac / ("Arial Bold.ttf" if bold else "Arial.ttf"),
                )
                if p.is_file()
            )
        ),
        size,
    )


def render(control, trial, output):
    keys = [pictures(path) for path in (control, trial)]
    result = json.loads((HERE / "results.json").read_bytes())
    heading, sub, text = font(42, True), font(29, True), font(23)
    paper, ink, muted = "#f6f4eb", "#12352c", "#415b51"

    def board_crop(image, box, size):
        native = tuple(round(n * 5 / 3) for n in box)
        return image.crop(native).resize(size, Image.Resampling.LANCZOS)

    def scene(frame):
        im = Image.new("RGB", (1280, 720), paper)
        draw = ImageDraw.Draw(im)
        draw.text((30, 19), "The rock that walked away", font=heading, fill=ink)
        draw.text((1015, 36), f"Game clock   {frame / 20:.2f} s", font=text, fill=muted)
        for i, name in enumerate(("Installed player", "Two-picture check")):
            left = 30 + 625 * i
            draw.text((left, 92), name, font=sub, fill=ink)
            with Image.open(keys[i][frame]) as game:
                im.paste(
                    board_crop(game, (353, 233, 585, 378), (592, 370)), (left, 140)
                )
                im.paste(board_crop(game, (626, 493, 830, 529), (388, 68)), (left, 522))
            marker = (left + (428 - 353) * 592 / 232, 140 + (284 - 233) * 370 / 145)
            if 1498 <= frame <= 1504:
                x, y = marker
                draw.rectangle(
                    (x - 17, y - 17, x + 17, y + 17), outline="#ffe969", width=3
                )
            if frame >= 1500:
                draw.text(
                    (left, 607),
                    ("Clicked here at 75.00 s" if i == 0 else "Waited at 75.00 s"),
                    font=sub,
                    fill=ink,
                )
        draw.text(
            (30, 672),
            "Same board, same first 374 moves. These are the pictures each player received.",
            font=text,
            fill=muted,
        )
        return im

    def scores():
        im = Image.new("RGB", (1280, 720), paper)
        d = ImageDraw.Draw(im)
        d.text((45, 55), "Did it dig more rock?", font=heading, fill=ink)
        for x, label in (
            (48, "Two-minute game"),
            (520, "Verified digs"),
            (875, "Paid buildings"),
        ):
            d.text((x, 203), label, font=sub, fill=muted)
        for i, month in enumerate(("september", "may")):
            group = result["games"][month]
            old, new = group["installed"], group["trial"]
            y = 282 + 95 * i
            d.text((48, y), month.capitalize(), font=heading, fill=ink)
            for x, field in ((520, "digs"), (875, "buildings")):
                d.text((x, y), f"{old[field]}  →  {new[field]}", font=heading, fill=ink)
        d.text((48, 524), "Installed player → two-picture check", font=sub, fill=ink)
        d.text(
            (48, 596),
            "Each dig needed a changed tile and a higher stone count in two game pictures.",
            font=text,
            fill=muted,
        )
        return im

    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pixel_format",
        "rgb24",
        "-video_size",
        "1280x720",
        "-framerate",
        "20",
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "19",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(output),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for tick in range(1480, 1641):
            raw = scene(tick).tobytes()
            for _ in range(40 if tick in (1500, 1532) else 1):
                proc.stdin.write(raw)
        final = scores().tobytes()
        for _ in range(100):
            proc.stdin.write(final)
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("FFmpeg could not encode the comparison")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("control", "trial", "output"):
        cli.add_argument(arg, type=Path)
    render(**vars(cli.parse_args()))
