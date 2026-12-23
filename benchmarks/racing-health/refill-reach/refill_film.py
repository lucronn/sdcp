"""Render matched player cameras and all four affected life scores."""

from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROAD = "descent2"
sys.path.insert(0, str(HERE.parent / "last-clear-turn"))
from film import Camera
from obstacle_film import GREEN, INK, MUTED, PAPER, text

FPS = 12
WIDTH, HEIGHT = 960, 600
LEFT = (57, 537)


def end_text(row):
    return f"{row['points']} points  ·  " + (
        f"crash at {row['frame'] / 20:.2f} s" if row["crashed"] else "finished 120 s"
    )


def render(root, output):
    data = json.loads((HERE / "measurements.json").read_bytes())
    assert data["comparable"]
    targets = json.loads((HERE / "choices.json").read_bytes())
    selected = {}
    for key in ("control", *targets):
        group, name = data["selected"][key].split("-", 1)
        assert name == key
        selected[key] = Camera(root / group / key / (ROAD + "-player"))
    names = ["first-trailing", "first-leading", "second-trailing", "second-leading"]
    assert set(names) == set(targets)
    case_seconds = 8
    duration = case_seconds * len(names) + 7
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pixel_format",
        "rgb24",
        "-video_size",
        "960x600",
        "-framerate",
        str(FPS),
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(output),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
        for index in range(duration * FPS):
            seconds = index / FPS
            image = Image.new("RGB", (WIDTH, HEIGHT), PAPER)
            draw = ImageDraw.Draw(image)
            if seconds < case_seconds * len(names):
                n = int(seconds // case_seconds)
                key = names[n]
                pick = targets[key]
                row = data["attempts"][data["selected"][key]]
                before, trial = row["life"].values()
                local = seconds - n * case_seconds
                # Hold the decision picture, then slow down the approach and
                # hold the last jointly pictured tick after the square passes.
                start = pick["frame"]
                limit = pick["contact_frame"] + 12
                tick = min(limit, start + int(max(0, local - 0.65) * 6.2))
                life, which = key.split("-")
                pickups = row["collections"]
                if len(pickups) == 2:
                    gap = (pickups[1]["frame"] - pickups[0]["frame"]) / 20
                    title = f"Two refills in {gap:.2f} seconds"
                else:
                    title = "Taking the first refill alone"
                text(draw, 54, 24, title, 39, INK, True)
                text(
                    draw,
                    56,
                    78,
                    f"Road 563074  ·  {life} life  ·  game clock {tick / 20:.2f} s",
                    20,
                    MUTED,
                )
                for x, camera, role, label, end in zip(
                    LEFT,
                    (selected["control"], selected[key]),
                    ("original", "trial"),
                    ("Contest driver", "Refill route"),
                    (before, trial),
                ):
                    text(draw, x, 126, label, 24, GREEN, True)
                    board = camera.at(tick, 352).copy()
                    reading = row["pictures_at_pickup"][role].get(str(tick))
                    if reading:
                        pen = ImageDraw.Draw(board)
                        for box in (
                            reading["observed_squares"]
                            + reading["other_observed_squares"]
                        ):
                            l, t, r, b = (v * 352 / 256 for v in box)
                            pen.rectangle(
                                (l - 3, t - 3, r + 3, b + 3), outline="#105faf", width=2
                            )
                    image.paste(board, (x, 165))
                    text(draw, x, 535, end_text(end), 21, INK, True)
                text(
                    draw,
                    56,
                    575,
                    f"Blue outlines mark visible refills. The trial has collected {sum(e['frame'] <= tick for e in pickups)} so far.",
                    16,
                    MUTED,
                )
            else:
                text(draw, 55, 49, "What each life scored", 43, INK, True)
                text(
                    draw,
                    57,
                    117,
                    "Each attempt started a separate two-minute organizer race.",
                    22,
                    MUTED,
                )
                cols = (58, 360, 610)
                for x, label in zip(
                    cols, ("Route tested", "Contest driver", "Refill route")
                ):
                    text(draw, x, 197, label, 23, GREEN, True)
                for i, key in enumerate(names):
                    life, which = key.split("-")
                    row = data["attempts"][data["selected"][key]]["life"]
                    y = 258 + i * 56
                    text(
                        draw,
                        cols[0],
                        y,
                        f"{life.capitalize()} life, {'first' if which == 'leading' else 'second'} square",
                        23,
                    )
                    for x, v in zip(cols[1:], row.values()):
                        text(
                            draw,
                            x,
                            y,
                            f"{v['points']}  ·  {v['frame'] / 20:.2f} s",
                            24,
                            INK,
                            True,
                        )
                text(
                    draw, 58, 521, "At 120 seconds the practice clock ends.", 21, MUTED
                )
            encoder.stdin.write(image.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Video encoder failed")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("recordings", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    render(args.recordings, args.output)
