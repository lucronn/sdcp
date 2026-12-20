"""Render the recorded maze board and measured cache lifetimes through turn 2,000."""

import argparse
from bisect import bisect_right
import json
from pathlib import Path
import subprocess
import tarfile

from PIL import Image, ImageDraw, ImageFont

from capture import REFERENCE

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
BG = "#f6f4ed"
NAVY = "#193d45"
ORANGE = "#ae512f"
GREEN = "#00796d"
FLOOR = "#fbf9ed"
WALL = "#344f53"
PLAYER = "#1977c0"
FLOWER = "#e38534"
BATTERY = "#47844b"
STAIR = "#795cab"


def state():
    filename = (
        REPO / REFERENCE / "three-move-detour/fresh-boards/april-11-parent.tar.xz"
    )
    with tarfile.open(filename) as ar:
        rows = [
            r
            for x in ar.extractfile("turns.jsonl")
            if (r := json.loads(x))["frame"] <= 8000
            and isinstance(r.get("maze_tiles"), str)
            and len(r["maze_tiles"]) == 600
            and r.get("hud")
        ]
    measurements = json.loads((HERE / "mac-pairs.json").read_bytes())["roles"]
    values = [
        measurements[r]["diagnostics"]["april-11"]["memory"]
        for r in ("parent", "candidate")
    ]
    stamps = [v[0] for v in values[0]["samples"]]
    assert stamps == [v[0] for v in values[1]["samples"]]
    return rows, [r["frame"] for r in rows], stamps, values


def film(out):
    rows, frames, stamps, values = state()
    fonts = REPO / "site/fonts"
    faces = {
        (s, b): ImageFont.truetype(
            str(fonts / ("dm-sans-bold.ttf" if b else "dm-sans.ttf")), s
        )
        for s in (17, 19, 22, 25, 32, 38, 44, 52)
        for b in (True, False)
    }
    start = frames[0]
    sampled = [round(start + (8000 - start) * n / 239) for n in range(240)] + [
        8000
    ] * 36
    colors = {"#": WALL, "@": PLAYER, "f": FLOWER, "b": BATTERY, ">": STAIR}
    args = [
        "ffmpeg",
        "-v",
        "error",
        "-n",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1280x720",
        "-r",
        "20",
        "-i",
        "pipe:0",
        "-an",
        "-c:v",
        "libx264",
        "-crf",
        "18",
        "-preset",
        "fast",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(out),
    ]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as proc:
        for frame in sampled:
            row = rows[bisect_right(frames, frame) - 1]
            image = Image.new("RGB", (1280, 720), BG)
            draw = ImageDraw.Draw(image)

            def text(x, y, string, size=22, color=NAVY, bold=False):
                draw.text(
                    (x, y), str(string), font=faces[size, bold], fill=color, anchor="lt"
                )

            text(44, 28, "What stays in memory after the maze changes?", 44, bold=True)
            text(46, 96, "2,000 recorded moves on the April 11 course", 25)
            draw.line((45, 143, 1234, 143), fill="#bbcac4", width=2)
            text(45, 170, "Recorded board", 32, bold=True)
            text(
                45,
                218,
                f"Floor {row['hud']['floor']}   /   {row['seconds']:.1f} game seconds",
                22,
            )
            x0, y0, sz = 45, 267, 17
            draw.rectangle((x0, y0, x0 + 30 * sz - 1, y0 + 20 * sz - 1), fill=FLOOR)
            for i, c in enumerate(row["maze_tiles"]):
                x, y = x0 + (i % 30) * sz, y0 + (i // 30) * sz
                if c == "#":
                    draw.rectangle((x, y, x + sz - 1, y + sz - 1), fill=WALL)
                elif c in colors:
                    draw.rounded_rectangle(
                        (x + 2, y + 2, x + sz - 3, y + sz - 3), radius=3, fill=colors[c]
                    )
            x = 46
            for name, color in (
                ("Player", PLAYER),
                ("Flower", FLOWER),
                ("Battery", BATTERY),
                ("Stairs", STAIR),
            ):
                draw.rectangle((x, 633, x + 14, 647), fill=color)
                text(x + 22, 629, name, 19)
                x += 126
            text(620, 170, "Evicted forecasts still in memory", 32, bold=True)
            text(620, 218, "The room cache keeps its eight most recent entries.", 22)
            j = bisect_right(stamps, frame) - 1
            for n, (v, title, color) in enumerate(
                zip(values, ("Before", "After"), (ORANGE, GREEN))
            ):
                count = v["samples"][j][2] if j >= 0 else 0
                y = 284 + n * 119
                text(620, y, title, 25, bold=True)
                text(1137, y - 5, count, 38, color, True)
                draw.rounded_rectangle(
                    (620, y + 50, 1198, y + 69), radius=6, fill="#dedfd4"
                )
                if count:
                    end = 620 + round(578 * count / max(1, values[0]["evictions"]))
                    draw.rounded_rectangle(
                        (620, y + 50, end, y + 69), radius=6, fill=color
                    )
            if frame >= 8000:
                text(620, 532, "Retained Python allocations", 22, bold=True)
                a, b = [v["retained_bytes"] / (1024 * 1024) for v in values]
                text(620, 568, f"{a:.2f} MiB   →   {b:.2f} MiB", 32, GREEN, True)
            text(
                45,
                683,
                "This measurement pauses cyclic collection to isolate ownership. Ordinary play leaves it enabled.",
                19,
            )
            proc.stdin.write(image.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("FFmpeg failed")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    film(p.parse_args().output)
