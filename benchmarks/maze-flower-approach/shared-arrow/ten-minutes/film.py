"""Make a synchronized time-lapse from the two original decision-camera streams."""

import argparse
import subprocess
from bisect import bisect_left
from functools import lru_cache
from io import BytesIO
from pathlib import Path

from audit import HERE, ledger, read
from camera_stream import frames
from PIL import Image, ImageDraw, ImageFont, ImageOps

SIZE = (1280, 720)
BG, FG, DIM, PANEL = "#101820", "#f4f6ef", "#b5c4cb", "#1c2934"
SIDES = (("parent", "Selected notebook", "#a9c7ff"), ("trial", "Early-arrow trial", "#84e0ae"))


@lru_cache(maxsize=16)
def font(size, bold=False):
    name = "dm-sans-bold.ttf" if bold else "dm-sans.ttf"
    return ImageFont.truetype(str(HERE.parents[3] / "site/fonts" / name), size)


def stamp(seconds):
    minutes, left = divmod(max(0, seconds), 60)
    return f"{int(minutes)}:{left:04.1f}"


def view(jpeg, tiles):
    with Image.open(BytesIO(jpeg)) as image:
        if tiles and tiles.count("@") == 1:
            w, h = image.size
            tile = min(h / 22, w / 30)
            bx, by = (w - 30 * tile) / 2, (h - 20 * tile) / 2
            y, x = divmod(tiles.index("@"), 30)
            left = min(max(x + 0.5 - 6, 0), 30 - 12)
            top = min(max(y + 0.5 - 3.6, 0), 20 - 7.2)
            crop = (
                round(bx + left * tile),
                round(by + top * tile),
                round(bx + (left + 12) * tile),
                round(by + (top + 7.2) * tile),
            )
            return image.crop(crop).resize((555, 333), Image.Resampling.NEAREST)
        return ImageOps.pad(image, (555, 333), color=(13, 19, 23))


def sampled(folder, rows, wanted):
    peak = 0
    for row, jpeg in frames(folder / "decisions.zst", rows):
        hud = row.get("hud")
        if hud:
            peak = max(peak, hud["score"])
        if row["frame"] in wanted:
            yield row, jpeg, peak


def scene(header, sub):
    im = Image.new("RGB", SIZE, BG)
    draw = ImageDraw.Draw(im)
    draw.text((45, 26), header, font=font(47, True), fill=FG)
    draw.text((47, 91), sub, font=font(28), fill=DIM)
    return im, draw


def panel(im, draw, index, label, color, image, line, score):
    x = 45 + index * 615
    draw.rounded_rectangle((x, 151, x + 581, 604), radius=10, fill=PANEL)
    draw.text((x + 14, 162), label, font=font(30, True), fill=color)
    im.paste(image, (x + 13, 214))
    draw.text((x + 14, 560), line, font=font(23), fill=FG)
    draw.text((x + 12, 615), score, font=font(33, True), fill=color)


def render(runs, audits, destination):
    maps = {role: ledger(runs / role) for role, _, _ in SIDES}
    common = sorted({r["frame"] for r in maps["parent"]} & {r["frame"] for r in maps["trial"]})
    wanted = {common[min(bisect_left(common, f), len(common) - 1)] for f in range(4, 12000, 40)}
    reports = {role: read(audits / role / "audit.json") for role, _, _ in SIDES}
    pair = [sampled(runs / role, maps[role], wanted) for role, _, _ in SIDES]
    destination.parent.mkdir(parents=True, exist_ok=True)
    command = [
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
        "12",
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
        str(destination),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for first, second in zip(*pair, strict=True):
            assert first[0]["frame"] == second[0]["frame"]
            now = first[0]["seconds"]
            im, draw = scene(
                "Ten minutes in the maze",
                "Same daily board  ·  Same clock  ·  Original decision pictures",
            )
            for i, ((role, label, color), (row, jpeg, peak)) in enumerate(
                zip(SIDES, (first, second), strict=True)
            ):
                hud = row.get("hud")
                line = (
                    f"Floor {hud['floor']}  ×  {hud['nutrients']} nutrients"
                    if hud
                    else "Waiting for the score display"
                )
                panel(
                    im, draw, i, label, color, view(jpeg, row.get("maze_tiles")), line, f"Best  {peak:,}"
                )
            draw.text(
                (47, 675),
                f"Game clock  {stamp(now)}     ·     24× speed     ·     Camera crops follow the players",
                font=font(22),
                fill=DIM,
            )
            encoder.stdin.write(im.tobytes())
        im, draw = scene(
            "Highest pictured scores",
            "Each panel shows the original picture when that player first reached its best.",
        )
        for i, (role, label, color) in enumerate(SIDES):
            report = reports[role]
            peak = report["pictured_peak"]
            raw = (audits / role / report["peak_image"]).read_bytes()
            row = next(r for r in maps[role] if r["frame"] == peak["frame"])
            panel(
                im,
                draw,
                i,
                label,
                color,
                view(raw, row.get("maze_tiles")),
                f"{stamp(peak['seconds'])}  ·  Floor {peak['floor']}  ×  {peak['nutrients']} nutrients",
                f"{peak['score']:,} points",
            )
        draw.text((47, 675), "Blarglike  ·  Local organizer practice", font=font(22), fill=DIM)
        data = im.tobytes()
        for _ in range(48):
            encoder.stdin.write(data)
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Video encoding failed")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("runs", "audits", "output"):
        p.add_argument(name, type=Path)
    a = p.parse_args()
    render(a.runs, a.audits, a.output)
