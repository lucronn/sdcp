"""Make the side-by-side replay from the organizer's original camera and control logs."""
from argparse import ArgumentParser
from bisect import bisect_right
from functools import cache
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FONTS = HERE.parents[2] / "site/fonts"
sys.path.insert(0, str(HERE.parent / "paired-arrows"))
from motion import field_bounds


@cache
def font(size, bold=False):
    return ImageFont.truetype(str(FONTS / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size)


def keys(names):
    return " + ".join(k.removeprefix("Arrow") for k in names) or "Release"


def control(turn):
    params = turn["params"]
    if turn["tool"] == "sequence":
        return " · ".join(keys(step["keys"]) for step in params["steps"])
    if turn["tool"] == "skip":
        return "Keep current plan"
    if turn["tool"] == "press_key":
        return params["key"]
    return turn["tool"]


class Race:
    def __init__(self, path):
        self.path = path
        packets = json.loads((path / "pictures.json").read_bytes())
        self.pictures = {round(seconds * 20): key for packet in packets for seconds, key in packet["recent"]}
        self.controls = [json.loads(line) for line in (path / "turns.jsonl").read_bytes().splitlines()]
        self.decisions = [row["frame"] for row in self.controls]
        self.bounds = field_bounds(self.file(max(self.pictures)))

    def file(self, tick):
        return self.path / "pictures" / (self.pictures[tick] + ".jpg")

    def show(self, canvas, draw, tick, left):
        key = self.pictures[tick]
        path = self.file(tick)
        assert sha256(path.read_bytes()).hexdigest() == key
        with Image.open(path) as original:
            road = original.convert("RGB").crop(self.bounds)
        canvas.paste(road.resize((476, 476), Image.Resampling.LANCZOS), (left, 142))
        index = bisect_right(self.decisions, tick) - 1
        phrase = control(self.controls[index]) if index >= 0 else "Waiting for first turn"
        draw.text((left, 628), "Keys", font=font(18), fill="#9fb3c8")
        draw.text((left + 56, 625), phrase, font=font(22, True), fill="#e8edf0")


def segment(i, split, end):
    if i < 20:
        return max(1, split - 19 + i), "Approaching the first different move"
    if i < 55:
        return split, "First different move on the same picture   ·   paused"
    if i < 115:
        return min(end, split + i - 54), "After the steering change"
    if i < 165:
        return end - 164 + i, "Last seconds of the race"
    return end, "Final picture   ·   paused"


def film(root, results, output):
    measured = json.loads(results.read_bytes())
    video = subprocess.Popen(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-f", "rawvideo",
                              "-pix_fmt", "rgb24", "-s", "1280x720", "-r", "20", "-i", "-",
                              "-an", "-c:v", "libx264", "-crf", "21", "-preset", "fast",
                              "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output)], stdin=subprocess.PIPE)
    try:
        for month in ("july", "september"):
            names = [month + "-release", month + "-trial"]
            pair = [Race(root / name) for name in names]
            first = measured["comparisons"][month]["first_different_control"]
            shared = sorted(set(pair[0].pictures) & set(pair[1].pictures))
            end = shared[-1]
            split = first["frame"] if first else min(200, end)
            if first:
                assert pair[0].pictures[split] == pair[1].pictures[split] == first["image"]
            for i in range(200):
                target, note = segment(i, split, end)
                tick = shared[max(0, bisect_right(shared, target) - 1)]
                if first is None and i < 115:
                    note = "Matched game clocks   ·   original footage"
                canvas = Image.new("RGB", (1280, 720), "#122135")
                draw = ImageDraw.Draw(canvas)
                draw.text((48, 12), "Should the racer hug the center?", font=font(39, True), fill="#f7f3e9")
                draw.text((50, 67), f"Off Line  /  {month.title()} road  /  {tick / 20:.2f} game seconds",
                          font=font(22), fill="#b8c8d7")
                draw.text((1174, 48), "1 / 2" if month == "july" else "2 / 2", font=font(20), fill="#b8c8d7")
                for race, x, tag, color in zip(pair, (100, 704), ("Released driver", "Wider steering"), ("#cbd8ec", "#9ce6c1")):
                    draw.text((x, 101), tag, font=font(26, True), fill=color)
                    race.show(canvas, draw, tick, x)
                draw.line((48, 665, 1232, 665), fill="#39506a", width=1)
                draw.text((49, 675), note, font=font(23), fill="#efe5d1")
                if i >= 165 and all(tick == measured["games"][name]["final"]["frame"] for name in names):
                    scores = [measured["games"][name]["final"]["score"] for name in names]
                    if None not in scores:
                        draw.text((1228, 675), f"Release {scores[0]}    /    Trial {scores[1]}",
                                  font=font(23, True), fill="#d6e4ef", anchor="ra")
                video.stdin.write(canvas.tobytes())
    finally:
        video.stdin.close()
        if video.wait():
            raise RuntimeError("Video encoding failed")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("stock", "results", "mp4"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    film(args.stock, args.results, args.mp4)
