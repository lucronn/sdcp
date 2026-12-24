"""Render two original cameras on the same game clock with independently scored input overlays."""

import subprocess
from argparse import ArgumentParser
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from score import HERE, read, read_game, score

SIZE = (1140, 740)
PAPER, INK, MUTED = "#f4f1ea", "#192c32", "#47575a"
FONTS = HERE.parents[2] / "site/fonts"


@lru_cache
def font(size, bold=False):
    return ImageFont.truetype(
        str(FONTS / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size
    )


@lru_cache(maxsize=120)
def camera(path):
    with Image.open(path) as picture:
        return picture.resize((510, 439), Image.Resampling.LANCZOS)


def render(root, output):
    frames, results, clicks = {}, {}, {}
    labels = read(HERE / "labels.json")["fresh"]
    for role in ("release", "trial"):
        source = root / ("fresh-" + role)
        frames[role] = dict(read_game(source)[0])
        results[role] = score(source, labels, role)
        clicks[role] = [
            click for rnd in results[role]["rounds"] for click in rnd["clicks"]
        ]
    assert results["trial"]["completed"] >= 4 and results["release"]["completed"] == 0

    def render_frame(tick, last=False):
        canvas = Image.new("RGB", SIZE, PAPER)
        draw = ImageDraw.Draw(canvas)
        draw.text(
            (38, 20), "One flash. Four remembered moves.", font=font(43, True), fill=INK
        )
        draw.text(
            (40, 81),
            "The game shows one new pad each round. The player must click the whole pattern.",
            font=font(24),
            fill=MUTED,
        )
        for role, x, title in (
            ("release", 37, "Released player"),
            ("trial", 592, "Player with cross-round memory"),
        ):
            draw.text((x, 142), title, font=font(26, True), fill=INK)
            key = frames[role][tick]
            canvas.paste(
                camera(root / ("fresh-" + role) / "pictures" / (key + ".jpg")), (x, 193)
            )
            accepted = [c for c in clicks[role] if c["applied"] <= tick]
            if accepted and tick - accepted[-1]["applied"] < 7:
                point = accepted[-1]["point"]
                px, py = x + point["x"] * 510 / 860, 193 + point["y"] * 439 / 740
                draw.ellipse((px - 13, py - 13, px + 13, py + 13), outline=INK, width=4)
                draw.ellipse((px - 9, py - 9, px + 9, py + 9), outline="white", width=3)
            level = next(
                h["level"]
                for h in results[role]["headings"]
                if h["first"] <= tick <= h["last"]
            )
            recent = [c for c in accepted if c["level"] == level]
            if last:
                note = f"{results[role]['completed']} verified rounds in 30 seconds"
            elif not level:
                note = "Opening board"
            else:
                note = f"Round {level}   ·   {len(recent)} of {level} pads clicked"
            draw.text((x, 654), note, font=font(24, True), fill=INK)
        when = (
            "Final delivered frame at 29.8 s"
            if last
            else f"Game clock   {tick / 20:.2f} s"
        )
        draw.text((40, 704), when, font=font(17), fill=MUTED)
        draw.text(
            (592, 704), "Ring = accepted click location", font=font(17), fill=MUTED
        )
        return canvas.tobytes()

    output.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1140x740",
        "-r",
        "20",
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-crf",
        "20",
        "-preset",
        "veryfast",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(output),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as movie:
        try:
            end = results["trial"]["headings"][5]["first"] + 14
            for tick in range(1, end + 1):
                movie.stdin.write(render_frame(tick))
            final = render_frame(596, True)
            for _ in range(60):
                movie.stdin.write(final)
        finally:
            movie.stdin.close()
        if movie.wait() != 0:
            raise RuntimeError("FFmpeg failed")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("records", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    render(args.records, args.output)
