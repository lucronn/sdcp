"""Render the first differing decision and both untouched final game counters."""

import argparse
from functools import lru_cache
from io import BytesIO
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

from audit import Episode, HERE, read

FONTS = HERE.parents[3] / "site/fonts"
BG, FG, MUTED = "#13212c", "#f5f4ef", "#bbcad2"
ACCENTS = {"release": "#f1bd76", "candidate": "#75dbc6"}
ROLES = ("release", "candidate")
LABELS = ("Released player", "Two-key trial")


@lru_cache(maxsize=None)
def font(size, bold=False):
    return ImageFont.truetype(
        str(FONTS / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size
    )


def words(draw, xy, value, size, color=FG, bold=False):
    draw.text(xy, value, font=font(size, bold), fill=color)


def canvas(title, subtitle):
    image = Image.new("RGB", (1088, 672), BG)
    draw = ImageDraw.Draw(image)
    words(draw, (34, 19), title, 42, bold=True)
    words(draw, (36, 82), subtitle, 21, MUTED)
    return image, draw


def picture(ep, frame):
    with Image.open(BytesIO(ep.images[ep.by_frame[frame]])) as img:
        return img.convert("RGB")


def compare_frame(board, frame, eps, diff, layouts, point):
    image, draw = canvas(
        "What fits in one decision?",
        "Two runs start with the same pieces. The game sends a new decision every 0.20 seconds.",
    )
    x, y, pitch = layouts[board.upper()]["first_center_and_pitch"]
    row = (
        point["positions"]["release"]["top"]
        if point and point["positions"]["release"]
        else 1
    )
    top = max(y - pitch // 2, y + (row - 3) * pitch - pitch // 2)
    crop = (x - pitch // 2, top, x + 9 * pitch + pitch // 2, top + 8 * pitch)
    for j, (role, caption) in enumerate(zip(ROLES, LABELS)):
        left = 36 + 520 * j
        words(draw, (left, 133), caption, 29, ACCENTS[role], True)
        key = diff["release"]["key"].removeprefix("Arrow")
        words(draw, (left, 183), key if not j else key + " then Down", 24)
        board_img = (
            picture(eps[role], frame)
            .crop(crop)
            .resize((490, 392), Image.Resampling.NEAREST)
        )
        image.paste(board_img, (left, 231))
    words(
        draw,
        (36, 630),
        f"Game clock   {frame / 20:.2f} seconds     |     Decision at {diff['frame'] / 20:.2f} seconds     |     Board {board.upper()}",
        20,
        MUTED,
    )
    return image


def final_image(games, stats):
    img, draw = canvas(
        "How many rows cleared?",
        "Both players got 60 seconds on each board. These are the games’ own final counters.",
    )
    for j, (role, caption) in enumerate(zip(ROLES, LABELS)):
        left = 208 + 428 * j
        words(draw, (left, 147), caption, 30, ACCENTS[role], True)
        for i, b in enumerate(("a", "c")):
            top = 217 + 179 * i
            ep = games[b][role]
            shot = picture(ep, max(ep.by_frame))
            x = shot.width // 2
            hud = shot.crop((x - 252, 275, x - 29, 385)).resize(
                (267, 132), Image.Resampling.LANCZOS
            )
            img.paste(hud, (left, top))
            if j == 0:
                words(draw, (37, top + 40), "Board " + b.upper(), 25, MUTED, True)
    totals = [sum(stats[b]["games"][r]["lines"] for b in ("a", "c")) for r in ROLES]
    words(
        draw,
        (35, 605),
        f"Verified from adjacent game pictures:   {totals[0]} rows released   /   {totals[1]} rows trial",
        24,
    )
    return img


def main(output):
    scores, ids = read(HERE / "results.json"), read(HERE / "notebooks.json")
    games = {
        b: {r: Episode(HERE / f"{b}-{r}", ids[r], seconds=60) for r in ROLES}
        for b in ("a", "c")
    }
    layouts = read(HERE.parent / "cameras.json")
    board = next(b for b in ("a", "c") if scores[b]["first_difference"])
    diff = scores[board]["first_difference"]
    point = next(
        (
            p
            for p in diff["pictures"]
            if all(p["positions"].values())
            and p["positions"]["release"]["left"] == p["positions"]["candidate"]["left"]
            and p["positions"]["release"]["top"] + 1
            == p["positions"]["candidate"]["top"]
        ),
        None,
    )
    if point is None:
        point = diff["pictures"][-1]
    anchor = diff["frame"]
    output.parent.mkdir(parents=True, exist_ok=True)
    args = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1088x672",
        "-r",
        "20",
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        "19",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(output),
    ]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as writer:

        def show(img, repeats):
            frame = img.tobytes()
            for _ in range(repeats):
                writer.stdin.write(frame)

        show(compare_frame(board, anchor, games[board], diff, layouts, point), 30)
        for frame in range(anchor + 1, point["frame"] + 1):
            show(compare_frame(board, frame, games[board], diff, layouts, point), 6)
        show(
            compare_frame(board, point["frame"], games[board], diff, layouts, point), 32
        )
        for frame in range(point["frame"] + 1, point["frame"] + 42):
            show(compare_frame(board, frame, games[board], diff, layouts, point), 1)
        final = final_image(games, scores)
        final.save(HERE / "final-counters.png")
        show(final, 70)
        writer.stdin.close()
        if writer.wait():
            raise RuntimeError("ffmpeg failed")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    main(cli.parse_args().output)
