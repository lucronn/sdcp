"""Place the two recorded Linux maze feeds on their measured wall clock."""

import argparse
import json
import subprocess
import sys
from bisect import bisect_right
from functools import lru_cache
from math import ceil
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from film import BG, DIM, TEAL, WHITE, font, shots

FPS, SPEED, SIZE = 15, 5, (1440, 748)
HOSTS = (("x86_64", "x86-64"), ("aarch64", "ARM64"))


@lru_cache(maxsize=16)
def picture(file):
    with Image.open(file) as image:
        result = image.convert("RGB")
        result.thumbnail((674, 425), Image.Resampling.LANCZOS)
        return result


def card(title, subtitle):
    base = Image.new("RGB", SIZE, BG)
    pen = ImageDraw.Draw(base)
    pen.text((34, 23), title, fill=WHITE, font=font(46, True))
    pen.text((36, 96), subtitle, fill=DIM, font=font(24))
    return base


def render(root, out):
    results = json.loads((HERE / "results.json").read_bytes())
    command = [
        "ffmpeg",
        "-y",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1440x748",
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
        "19",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(out),
    ]
    count, cues = 0, {}
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:

        def send(image, frames=1):
            nonlocal count
            data = image.tobytes()
            for _ in range(frames):
                encoder.stdin.write(data)
            count += frames

        for arch, host in HOSTS:
            cues[arch] = round(count / FPS, 3)
            base = card(
                "Same maze, two Linux displays",
                f"{host}    /    Same notebook and seed    /    First pair, played at 5× real time",
            )
            pen = ImageDraw.Draw(base)
            panels = (36, 736)
            for x, name in zip(
                panels,
                ("Headless Chromium", "Chromium in a virtual display"),
                strict=True,
            ):
                pen.text(
                    (x, 162), name, font=font(30, True), fill=WHITE if x == 36 else TEAL
                )
            streams = [shots(root / arch / name) for name in ("headless-1", "xvfb-1")]
            last = max(times[-1] for _, times in streams)
            for n in range(ceil(last * FPS / SPEED) + 1):
                wall = n * SPEED / FPS
                image = base.copy()
                pen = ImageDraw.Draw(image)
                for x, (rows, times) in zip(panels, streams, strict=True):
                    obs = rows[max(0, bisect_right(times, wall) - 1)]
                    frame = picture(root / arch / "pictures" / (obs["image"] + ".jpg"))
                    image.paste(frame, (x + (674 - frame.width) // 2, 224))
                    pen.text(
                        (x, 675),
                        f"Game clock   {obs['seconds']:.1f} s",
                        fill=WHITE,
                        font=font(26, True),
                    )
                pen.text(
                    (1397, 100),
                    f"{min(wall, last):.1f} s since first picture",
                    font=font(24),
                    fill=DIM,
                    anchor="ra",
                )
                send(image)

        cues["results"] = round(count / FPS, 3)
        final = card(
            "Real seconds for 30 seconds of maze",
            "The organizer’s episode clock starts after loading. In pair 2 the virtual display went first.",
        )
        pen = ImageDraw.Draw(final)
        for x, label in ((840, "Headless"), (1352, "Virtual display")):
            pen.text((x, 184), label, font=font(30, True), fill=DIM, anchor="ra")
        for i, (arch, host) in enumerate(HOSTS):
            for pair in (1, 2):
                y = 255 + (i * 2 + pair - 1) * 87
                pen.text(
                    (44, y),
                    f"{host}   /   pair {pair}",
                    font=font(34, True),
                    fill=WHITE,
                )
                for x, mode, col in ((840, "headless", WHITE), (1352, "xvfb", TEAL)):
                    value = results[arch]["games"][f"{mode}-{pair}"]["episode_wall_s"]
                    pen.text(
                        (x, y),
                        f"{value:.1f} s",
                        font=font(38, True),
                        fill=col,
                        anchor="ra",
                    )
        draws = sum(
            g["frames_drawn"]
            for h in results.values()
            for name, g in h["games"].items()
            if name != "xvfb-full"
        )
        pen.text(
            (44, 646),
            f"{draws:,} pictures drawn across the eight 30-second games.",
            fill=DIM,
            font=font(25),
        )
        send(final, FPS * 6)
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Could not encode the synchronized pictures")
    return {"cues": cues, "duration_s": round(count / FPS, 3), "wall_speed": SPEED}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("originals", type=Path)
    cli.add_argument("out", type=Path)
    args = cli.parse_args()
    info = render(args.originals, args.out)
    (args.out.parent / "film.json").write_text(json.dumps(info, indent=2) + "\n")
