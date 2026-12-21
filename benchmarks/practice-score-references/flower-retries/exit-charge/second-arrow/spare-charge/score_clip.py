"""Show the two original entrances and the actual December game seconds leading to its best score."""

from functools import lru_cache
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont
from bundles import HERE, restore

SECOND = HERE / "supply-shortage"
FONTS = next(p / "site/fonts" for p in HERE.parents if (p / "site/fonts").is_dir())
SIZE = (704, 440)
FIRST, LAST = 7536, 7644
INK, PAPER, MUTED, MINT, RULE = "#10252a", "#f4f0e6", "#bdcec9", "#92ecc7", "#476060"


@lru_cache
def font(size, bold=False):
    return ImageFont.truetype(
        str(FONTS / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size
    )


def text(draw, x, y, string, size, fill=PAPER, bold=False):
    draw.text((x, y), string, font=font(size, bold), fill=fill, anchor="lt")


def screen(frame, row):
    canvas = Image.new("RGB", (1280, 720), INK)
    draw = ImageDraw.Draw(canvas)
    text(
        draw,
        40,
        30,
        "December 11. Watch the score as the player climbs.",
        42,
        bold=True,
    )
    text(
        draw,
        41,
        99,
        "The player reads the pictured board and chooses its next arrow locally.",
        24,
        MUTED,
    )
    draw.line((40, 146, 1240, 146), fill=RULE, width=2)
    canvas.paste(frame, (40, 175))
    draw.rectangle((40, 175, 744, 615), outline=RULE, width=2)
    hud = row["hud"]
    when = row["seconds"]
    text(draw, 790, 187, f"GAME TIME    {int(when) // 60}:{when % 60:04.1f}", 22, MUTED)
    text(draw, 786, 249, f"{hud['score']:,}", 80, MINT, True)
    text(draw, 790, 346, "points", 28)
    text(
        draw, 790, 426, f"Floor {hud['floor']} × {hud['nutrients']} food", 30, bold=True
    )
    text(draw, 790, 482, f"{hud['battery']} charge left", 26)
    draw.line((40, 640, 1240, 640), fill=RULE, width=2)
    text(
        draw,
        40,
        662,
        "The previously selected notebook's best on this board was 1,216.",
        23,
    )
    return canvas.tobytes()


def render():
    with TemporaryDirectory() as temp:
        root = Path(temp)
        restore(SECOND / "december.tar.xz", root, HERE.parent / "december.tar.xz")
        rows = [
            r
            for r in map(json.loads, (root / "turns.jsonl").read_text().splitlines())
            if FIRST <= r["frame"] <= LAST
        ]
    assert [r["frame"] for r in rows] == list(range(FIRST, LAST + 1, 4))
    assert all(
        r.get("maze_tiles")
        and r["hud"]["score"] == r["hud"]["nutrients"] * r["hud"]["floor"]
        for r in rows
    )
    assert rows[0]["hud"]["score"] == 1189 and rows[-1]["hud"]["score"] == 1260
    start = (FIRST // 4 - 1) / 5
    decode = [
        "ffmpeg",
        "-v",
        "error",
        "-threads",
        "1",
        "-ss",
        str(start),
        "-i",
        str(SECOND / "full-december-supply-rule.mp4"),
        "-vf",
        f"scale={SIZE[0]}:{SIZE[1]}:flags=lanczos",
        "-filter_threads",
        "1",
        "-frames:v",
        str(len(rows)),
        "-threads",
        "1",
        "-pix_fmt",
        "rgb24",
        "-f",
        "rawvideo",
        "-",
    ]
    raw = subprocess.check_output(decode)
    stride = SIZE[0] * SIZE[1] * 3
    assert len(raw) == len(rows) * stride
    args = [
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
        "10",
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-threads",
        "1",
        "-crf",
        "17",
        "-preset",
        "veryfast",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(HERE / "the-last-few-moves.mp4"),
    ]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as proc:
        with Image.open(HERE / "two-entrances.jpg") as im:
            opening = im.convert("RGB").tobytes()
        for _ in range(70):
            proc.stdin.write(opening)
        for i, row in enumerate(rows):
            image = Image.frombytes("RGB", SIZE, raw[i * stride : (i + 1) * stride])
            pictured = screen(image, row)
            proc.stdin.write(pictured)
            proc.stdin.write(pictured)
        for _ in range(160 - 70 - 2 * len(rows)):
            proc.stdin.write(pictured)
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Comparison could not be encoded")


if __name__ == "__main__":
    render()
