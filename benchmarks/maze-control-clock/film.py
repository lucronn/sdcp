"""Play delivered decision pictures against measured wall time, then show the four timing pairs."""

import argparse
import json
import subprocess
from bisect import bisect_right
from functools import lru_cache
from math import ceil
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FONTS = HERE.parents[1] / "site/fonts"
WHITE, DIM, TEAL, BG = "#f1f5f6", "#b4c5d0", "#9cdec1", "#101d28"
SIZE = (1440, 718)
FPS, SPEED = 20, 4


@lru_cache
def font(size, bold=False):
    return ImageFont.truetype(
        str(FONTS / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size
    )


def seconds(value):
    return f"{value:.1f} s"


def shots(folder):
    rows = json.loads((folder / "turns.json").read_bytes())
    origin = rows[0]["request_ns"]
    elapsed = [(r["request_ns"] - origin) / 1e9 for r in rows]
    return rows, elapsed


def render(root, out):
    result = json.loads((HERE / "results.json").read_bytes())
    cues = {}
    total = 0

    @lru_cache(maxsize=12)
    def picture(path):
        with Image.open(path) as im:
            return im.resize((672, 420), Image.Resampling.LANCZOS)

    cmd = [
        "ffmpeg",
        "-y",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1440x718",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(out),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
        for arch, course, machine in [
            ("x86_64", "A", "x86-64"),
            ("aarch64", "B", "ARM64"),
        ]:
            valid = result[arch]["pairs"][course]["valid"]
            base = Image.new("RGB", SIZE, BG)
            pen = ImageDraw.Draw(base)
            pen.text(
                (32, 16),
                "How much time does choosing a move cost?",
                font=font(43, True),
                fill=WHITE,
            )
            if valid:
                caption = "Same maze, same moves. Each picture appears at its recorded time."
            else:
                caption = "These runs diverged. Their clocks cannot isolate the cost of choosing a move."
            pen.text((34, 81), caption, font=font(24), fill=DIM)
            pen.text((32, 143), "Released notebook", font=font(30, True), fill=WHITE)
            pen.text((736, 143), "Recorded controls", font=font(30, True), fill=TEAL)
            pen.text(
                (32, 647),
                f"Linux {machine}  /  seed {course}  /  4× real time",
                font=font(23),
                fill=DIM,
            )
            streams = [
                shots(root / arch / (course + "-" + role))
                for role in ("live", "playback")
            ]
            end = max(times[-1] for _, times in streams)
            cues[arch] = round(total / FPS, 2)
            for tick in range(ceil(end * FPS / SPEED) + 1):
                elapsed = tick * SPEED / FPS
                frame = base.copy()
                pen = ImageDraw.Draw(frame)
                for x, (rows, times) in zip((32, 736), streams, strict=True):
                    row = rows[max(0, bisect_right(times, elapsed) - 1)]
                    frame.paste(
                        picture(root / arch / "pictures" / (row["image"] + ".jpg")),
                        (x, 199),
                    )
                    pen.text(
                        (x + 672, 147),
                        f"{row['seconds']:.1f} game seconds",
                        anchor="ra",
                        font=font(22),
                        fill=DIM,
                    )
                pen.text(
                    (1407, 648),
                    f"{min(elapsed, end):.1f} s since first picture",
                    anchor="ra",
                    font=font(23),
                    fill=DIM,
                )
                encoder.stdin.write(frame.tobytes())
                total += 1
        cues["results"] = round(total / FPS, 2)
        card = Image.new("RGB", SIZE, BG)
        pen = ImageDraw.Draw(card)
        pen.text(
            (38, 24), "Real time for 30 game seconds", font=font(47, True), fill=WHITE
        )
        pen.text(
            (40, 98),
            "The organizer’s episode clock excludes loading.",
            font=font(25),
            fill=DIM,
        )
        for x, label in (
            (670, "Released"),
            (962, "Playback"),
            (1389, "Decision CPU saved"),
        ):
            pen.text((x, 184), label, anchor="ra", fill=DIM, font=font(29))
        for i, (arch, c, label) in enumerate(
            [
                ("x86_64", "A", "x86-64   /   A"),
                ("x86_64", "B", "x86-64   /   B"),
                ("aarch64", "A", "ARM64   /   A"),
                ("aarch64", "B", "ARM64   /   B"),
            ]
        ):
            y = 255 + i * 87
            pen.text((40, y), label, fill=WHITE, font=font(33, True))
            for x, role, color in ((670, "live", WHITE), (962, "playback", TEAL)):
                arm = result[arch]["arms"][c + "-" + role]
                pen.text(
                    (x, y),
                    seconds(arm["episode_wall_s"]),
                    anchor="ra",
                    fill=color,
                    font=font(37, True),
                )
            comparison = result[arch]["pairs"][c]
            saved = (
                f"{comparison['cpu_reduction_pct']:.1f}%"
                if comparison["valid"]
                else "unmatched"
            )
            pen.text((1389, y), saved, anchor="ra", fill=WHITE, font=font(37, True))
        valid = sum(
            p["valid"] for worker in result.values() for p in worker["pairs"].values()
        )
        same_route = all(
            worker["between_seeds"]
            == {"controls": 149, "held_states": 149, "camera_frames": 596}
            for worker in result.values()
        )
        footer = f"{valid} of 4 pairs matched every decision and camera picture."
        if same_route:
            footer += " Both seeds gave the same route."
        pen.text(
            (40, 643),
            footer,
            fill=DIM,
            font=font(24),
        )
        raw = card.tobytes()
        for _ in range(6 * FPS):
            encoder.stdin.write(raw)
            total += 1
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("FFmpeg could not encode the comparison")
    return {"cues": cues, "duration_s": round(total / FPS, 2), "wall_speed": SPEED}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("originals", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    value = render(args.originals, args.output)
    path = HERE / "film.json"
    if args.write:
        path.write_text(json.dumps(value, indent=2) + "\n")
    else:
        assert json.loads(path.read_bytes()) == value
    print(value)
