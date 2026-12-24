"""Make a side-by-side replay from the original public game camera archive."""

from argparse import ArgumentParser
from bisect import bisect_right
from functools import lru_cache
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FPS = 10
BG = (16, 24, 38)
LIGHT = (235, 241, 249)
MUTED = (182, 197, 213)
GOLD = (255, 208, 102)
GREEN = (132, 231, 195)


def font(size, bold=False):
    names = (
        ("DejaVuSans-Bold.ttf", "Arial Bold.ttf")
        if bold
        else ("DejaVuSans.ttf", "Arial.ttf")
    )
    for name in names:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)


HEAD = font(42, True)
LABEL = font(28, True)
BODY = font(23)
SMALL = font(20)


class Track:
    def __init__(self, folder, judge):
        self.folder = folder
        data = json.loads((folder / "pictures.json").read_bytes())
        timeline = {
            round(t * 20): key
            for item in data
            for t, key in item["recent"] + [[item["seconds"], item["image"]]]
        }
        self.frames = sorted(timeline)
        self.keys = [timeline[t] for t in self.frames]
        xs, ys = judge["x"], judge["y"]
        pitch_x, pitch_y = xs[1] - xs[0], ys[1] - ys[0]
        self.box = (
            max(0, xs[0] - round(0.70 * pitch_x)),
            max(0, ys[0] - round(0.64 * pitch_y)),
            min(judge["size"][0], xs[-1] + round(0.70 * pitch_x)),
            min(judge["size"][1], ys[-1] + round(0.64 * pitch_y)),
        )

    @lru_cache(maxsize=8)
    def crop(self, key):
        with Image.open(self.folder / "pictures" / (key + ".jpg")) as im:
            board = im.convert("RGB").crop(self.box)
        factor = min(548 / board.width, 382 / board.height)
        return board.resize(
            (round(board.width * factor), round(board.height * factor)),
            Image.Resampling.LANCZOS,
        )

    def at(self, frame):
        i = max(0, bisect_right(self.frames, frame) - 1)
        return self.crop(self.keys[i])


def result(row):
    return {
        "tie": "Draw",
        "player win": "Win",
        "computer win": "Loss",
        "unfinished": "Unfinished",
    }[row["outcome"]]


def scene(caption, tracks, rows, clock, rate):
    im = Image.new("RGB", (1280, 720), BG)
    draw = ImageDraw.Draw(im)
    draw.text((48, 34), caption, font=HEAD, fill=LIGHT)
    clock_text = f"{clock / 20:4.1f} game seconds" + (
        f"   ·   {rate}× replay" if rate > 1 else ""
    )
    draw.text((50, 97), clock_text, font=BODY, fill=MUTED)
    for i, (track, row, label) in enumerate(
        zip(tracks, rows, ("Selected notebook", "Trial notebook"), strict=True)
    ):
        x = 47 + i * 616
        draw.text((x, 161), label, font=LABEL, fill=GREEN if i else LIGHT)
        picture = track.at(clock)
        im.paste(
            picture, (x + (560 - picture.width) // 2, 215 + (382 - picture.height) // 2)
        )
        played = sum(
            m["side"] == "player" and m["frame"] <= clock for m in row["moves"]
        )
        line = f"{played} confirmed " + ("drop" if played == 1 else "drops")
        if row["terminal_frame"] is not None and clock >= row["terminal_frame"]:
            line += "   ·   " + result(row)
        draw.text((x, 620), line, font=LABEL, fill=GOLD if i else LIGHT)
    draw.text(
        (49, 676),
        "Original organizer pictures  ·  Same rules and opponent in each pair",
        font=SMALL,
        fill=MUTED,
    )
    return im


def render(root, report, out):
    judges = json.loads((HERE / "judge-cameras.json").read_bytes())
    process = subprocess.Popen(
        [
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
            "1280x720",
            "-r",
            str(FPS),
            "-i",
            "-",
            "-an",
            "-c:v",
            "libx264",
            "-crf",
            "20",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(out),
        ],
        stdin=subprocess.PIPE,
    )
    try:
        for course, title, tag in [
            ("development", "First opponent", "development"),
            ("transfer", "Independent opponent", "offline"),
        ]:
            rows = [report[tag + "-" + role] for role in ("control", "trial")]
            tracks = [
                Track(root / (tag + "-" + role), judges[course])
                for role in ("control", "trial")
            ]
            end = rows[1]["terminal_frame"] or 596
            rate = 1 if end <= 270 else 2
            end = min(end + 24, 596)
            for clock in range(1, end + 1, round(20 / FPS) * rate):
                process.stdin.write(scene(title, tracks, rows, clock, rate).tobytes())
            hold = scene(title, tracks, rows, end, rate).tobytes()
            for _ in range(10):
                process.stdin.write(hold)
        im = Image.new("RGB", (1280, 720), BG)
        d = ImageDraw.Draw(im)
        d.text((68, 80), "Two independently authored boards", font=HEAD, fill=LIGHT)
        for i, (case, name) in enumerate(
            [("development", "First opponent"), ("offline", "Independent opponent")]
        ):
            row = report[case + "-trial"]
            y = 240 + i * 125
            d.text((70, y), name, font=LABEL, fill=MUTED)
            d.text(
                (580, y),
                f"{result(row)}   ·   {row['confirmed_clicks']} confirmed drops",
                font=LABEL,
                fill=GOLD,
            )
        d.text(
            (70, 590),
            "A drop counts when an accepted click lands a disc in the pictured column.",
            font=BODY,
            fill=LIGHT,
        )
        hold = im.tobytes()
        for _ in range(33):
            process.stdin.write(hold)
    finally:
        process.stdin.close()
        if process.wait() != 0:
            raise RuntimeError("FFmpeg did not finish the replay")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("originals", type=Path)
    parser.add_argument("report", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    render(args.originals, json.loads(args.report.read_bytes()), args.output)
