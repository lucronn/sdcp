"""Compare the same piece of road in three native recordings, then show each life ending."""

import json
import subprocess
import sys
from argparse import ArgumentParser
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent

sys.path.insert(0, str(HERE.parent / "last-clear-turn"))
from film import Camera
from obstacle_film import GREEN, INK, MUTED, PAPER, text

FPS = 12
LEFT = (34, 348, 662)
NAMES = ("Selected driver", "Skip the right turn", "Three left ticks")
SIZE = 264


def footage(root, results, case):
    group = results["selected"][case].removesuffix("-" + case)
    folder = root / group / case
    audit = json.loads((folder / "player-audit.json").read_bytes())
    return Camera(folder / (audit["road"] + "-player"))


def panels(canvas, draw, cams, frames, captions):
    for x, name, camera, tick, lines in zip(
        LEFT, NAMES, cams, frames, captions, strict=True
    ):
        text(draw, x, 120, name, 23, GREEN, True)
        canvas.paste(camera.at(tick, SIZE), (x, 159))
        text(draw, x, 443, lines[0], 22, INK, True)
        text(draw, x, 480, lines[1], 17, MUTED)


def film(root, output):
    results = json.loads((HERE / "measurements.json").read_bytes())
    assert results["comparable"]
    choices = json.loads((HERE / "choices.json").read_bytes())
    rows = {
        case: results["attempts"][name] for case, name in results["selected"].items()
    }
    cameras = {case: footage(root, results, case) for case in rows}
    titles = (
        "Selected driver",
        "Skip right · life 1",
        "Skip right · life 5",
        "Three left · life 1",
        "Three left · life 5",
    )
    command = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "960x600",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-an",
        "-vcodec",
        "libx264",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(output),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for frame in range(39 * FPS):
            elapsed = frame / FPS
            canvas = Image.new("RGB", (960, 600), PAPER)
            draw = ImageDraw.Draw(canvas)
            if elapsed < 30:
                life = "first" if elapsed < 15 else "fifth"
                local = elapsed % 15
                role = ("control", life, "escape-" + life)
                cams = [cameras[r] for r in role]
                start = choices[life]["frame"]
                if local < 9:
                    tick = start - 4 + int(local * 4.5)
                    text(
                        draw, 34, 24, f"One decision on the {life} life", 40, INK, True
                    )
                    text(
                        draw,
                        35,
                        80,
                        "Orange costs health. The green stripe earns points. All three clocks are synchronized.",
                        20,
                        MUTED,
                    )
                    samples = (
                        rows[life]["windows"]["original"],
                        rows[life]["windows"]["changed"],
                        rows["escape-" + life]["windows"]["changed"],
                    )
                    captions = []
                    for sample in samples:
                        point = sample[str(tick)]
                        if point.get("clear"):
                            value = f"Gauge   {point['filled_rows']} / 16"
                        else:
                            value = (
                                "Gauge obscured"
                                if point.get("car")
                                else "Gauge out of view"
                            )
                        captions.append((value, f"Game clock   {tick / 20:.2f} s"))
                    panels(canvas, draw, cams, [tick] * 3, captions)
                    text(
                        draw,
                        35,
                        545,
                        "Only one steering decision changes. The driver is back in control 0.20 seconds later."
                        if local < 4
                        else "The car on the right steers left, then immediately steers back toward the obstacle.",
                        18,
                        INK,
                    )
                else:
                    ends = [
                        rows[life]["life"]["original"],
                        rows[life]["life"]["changed"],
                        rows["escape-" + life]["life"]["changed"],
                    ]
                    text(draw, 34, 24, f"Where the {life} life ended", 40, INK, True)
                    text(
                        draw,
                        35,
                        80,
                        "Each camera stops at its own crash card or at the last picture before time ran out.",
                        20,
                        MUTED,
                    )
                    ticks = [
                        e["frame"] if e["crashed"] else max(c.frames)
                        for c, e in zip(cams, ends, strict=True)
                    ]
                    captions = [
                        (
                            f"{e['score']} points",
                            ("Crash" if e["crashed"] else "Finish")
                            + f" at {e['frame'] / 20:.2f} s",
                        )
                        for e in ends
                    ]
                    panels(canvas, draw, cams, ticks, captions)
                    text(
                        draw,
                        35,
                        545,
                        "After the first obstacle cleared, all three cars showed the same half-full gauge.",
                        19,
                        INK,
                    )
            else:
                text(draw, 35, 28, "The full two minutes", 43, INK, True)
                text(
                    draw,
                    36,
                    90,
                    "Five separate runs on practice road 507116.",
                    22,
                    MUTED,
                )
                for x, heading in zip(
                    (36, 476, 735), ("Driver", "Best life", "Crashes")
                ):
                    text(draw, x, 162, heading, 22, GREEN, True)
                for i, (case, title) in enumerate(
                    zip(
                        ("control", "first", "fifth", "escape-first", "escape-fifth"),
                        titles,
                        strict=True,
                    )
                ):
                    row = rows[case]
                    y = 215 + i * 53
                    for x, value in zip(
                        (36, 476, 735),
                        (title, str(row["best"]), str(len(row["cards"]))),
                    ):
                        text(draw, x, y, value, 26, INK, True)
                text(
                    draw,
                    36,
                    523,
                    "Each change was tested on one familiar road. The contest download stays the same.",
                    20,
                    MUTED,
                )
            encoder.stdin.write(canvas.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("ffmpeg failed")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("recordings", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    film(args.recordings, args.output)
