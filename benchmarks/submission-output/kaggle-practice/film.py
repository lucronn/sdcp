"""Render a time-lapse from the already verified original Kaggle camera samples."""

import argparse
from bisect import bisect_right
from functools import lru_cache
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont, ImageOps

from review import GAMES, HERE, cameras, read

SIZE = (1280, 864)
FPS = 12
INK, SECONDARY, BACK, LINE = "#faf9f5", "#b5c2c3", "#10191b", "#334448"
GREEN, AMBER = "#91e8c5", "#ffd496"


@lru_cache
def font(size, bold=False):
    name = "dm-sans-bold.ttf" if bold else "dm-sans.ttf"
    return ImageFont.truetype(str(HERE.parents[2] / "site/fonts" / name), size)


def clock(seconds):
    minutes, rest = divmod(seconds, 60)
    return f"{int(minutes)}:{rest:04.1f}"


def movie(circuit, report, output):
    games = {g["game"]: g for g in report["games"]}
    registry = read(HERE.parent / "public-roster/games.json")["games"]
    receipts = {r["game"]: r for r in read(circuit / "practice.json")["episodes"]}
    samplers = {}
    for game in GAMES:
        record = receipts[game]
        root = circuit / record["evidence_directory"]
        camera = cameras(root, record["steps"])
        if camera != games[game]["camera"] or not camera["verified_samples"]:
            raise ValueError(f"Camera evidence differs for {game}")
        paths = sorted((root / "camera").glob("*.jpg"), key=lambda p: int(p.stem))
        samplers[game] = (camera["pictured_seconds"], paths)
    moments = sorted(set(t for times, _ in samplers.values() for t in times))
    recording = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                 "-s", f"{SIZE[0]}x{SIZE[1]}", "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264", "-crf", "20",
                 "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output)]

    @lru_cache(maxsize=8)
    def photo(path):
        with Image.open(path) as image:
            return ImageOps.contain(image.convert("RGB"), (588, 292), Image.Resampling.LANCZOS)

    with subprocess.Popen(recording, stdin=subprocess.PIPE) as encoder:
        for moment in moments:
            canvas = Image.new("RGB", SIZE, BACK)
            pen = ImageDraw.Draw(canvas)
            pen.text((36, 18), "Four games on a Kaggle CPU", font=font(40, True), fill=INK)
            caption = "Opening samples every 0.4 game seconds" if moment <= 12 else "One sample every 30 game seconds"
            pen.text((38, 76), caption, font=font(22), fill=SECONDARY)
            for index, game in enumerate(GAMES):
                x, y = 36 + (index % 2) * 620, 120 + (index // 2) * 362
                times, paths = samplers[game]
                i = bisect_right(times, moment) - 1
                pen.text((x, y), registry[game]["title"], font=font(26, True), fill=INK)
                if i < 0:
                    continue
                image = photo(paths[i])
                label = ("Last sample  " if moment > times[-1] else "") + clock(times[i])
                pen.text((x + 588, y + 4), label, anchor="ra", font=font(21), fill=SECONDARY)
                pen.rectangle((x, y + 44, x + 588, y + 336), fill="#070b0c")
                canvas.paste(image, (x + (588-image.width)//2, y + 44 + (292-image.height)//2))
            encoder.stdin.write(canvas.tobytes() * (3 if moment <= 12 else 6))
        canvas = Image.new("RGB", SIZE, BACK)
        pen = ImageDraw.Draw(canvas)
        pen.text((58, 69), "How much game time did it reach?", font=font(48, True), fill=INK)
        pen.text((60, 150), "Each game had a ten-minute target and 2,999 scheduled decisions.",
                 font=font(26), fill=SECONDARY)
        for i, game in enumerate(GAMES):
            y = 260 + i * 112
            row = games[game]
            pen.line((60, y-13, 1215, y-13), fill=LINE)
            pen.text((62, y), registry[game]["title"], font=font(33, True), fill=INK)
            pen.text((710, y), clock(row["seconds"]), font=font(34, True), anchor="ra",
                     fill=GREEN if row["qualifies"] else AMBER)
            pen.text((1210, y+7), f"{row['applied']:,} replies applied", font=font(25), anchor="ra", fill=SECONDARY)
        pen.text((62, 760), "Unscored public practice  ·  Organizer clocks and input counts", font=font(23), fill=SECONDARY)
        data = canvas.tobytes()
        for _ in range(4 * FPS):
            encoder.stdin.write(data)
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("ffmpeg failed to encode the practice film")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("circuit", type=Path)
    parser.add_argument("scorecard", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    movie(args.circuit, read(args.scorecard), args.output)
