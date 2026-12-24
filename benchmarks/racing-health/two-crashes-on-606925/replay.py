"""Show the two registered moves, their actual game pictures, and each affected life."""

from argparse import ArgumentParser
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw
from original import HERE, HEALTH, read

sys.path.insert(0, str(HEALTH / "last-clear-turn"))
from film import Camera
from obstacle_film import GREEN, INK, MUTED, PAPER, text

FPS = 10
PANELS = (42, 659)
CASES = (
    ("first-life", "One extra tap to the right"),
    ("second-life", "The same right taps, 100 ms earlier"),
)


def keys_text(keys):
    return "   ".join(k[0].removeprefix("Arrow") if k else "Wait" for k in keys)


def canvas(title, subtitle):
    image = Image.new("RGB", (1280, 720), PAPER)
    draw = ImageDraw.Draw(image)
    text(draw, 40, 28, title, 42, INK, True)
    text(draw, 42, 101, subtitle, 24, MUTED)
    return image, draw


def selected(work, result, case):
    group, name = result["selected_attempts"][case].split("-", 1)
    if case != name:
        raise ValueError("Different registered case")
    return Camera(work / group / case / "width05-player")


def shots(work):
    result = read(HERE / "measurements.json")
    targets = read(HERE / "choices.json")
    control = selected(work, result, "control")
    if not result["attempts"][result["selected_attempts"]["control"]]["eligible"]:
        raise ValueError("The reference race must reproduce the original camera.")
    for name, title in CASES:
        target = targets[name]
        trial = selected(work, result, name)
        row = result["attempts"][result["selected_attempts"][name]]
        if not row["eligible"]:
            image, draw = canvas(
                title, "The recordings could not establish what this change did."
            )
            tick = target["frame"]
            for x, cam, label in zip(
                PANELS, (control, trial), ("Current driver", "Test run")
            ):
                text(draw, x, 155, label, 29, INK, True)
                image.paste(cam.at(tick, 336), (x, 210))
            text(
                draw,
                42,
                586,
                f"The test answered {row['controls']} of 599 turns.",
                28,
                INK,
                True,
            )
            text(
                draw,
                42,
                646,
                f"Both cameras at the planned decision, {tick / 20:.2f} seconds.",
                23,
                MUTED,
            )
            yield image.tobytes(), 50
            continue
        frame = target["frame"]
        old, new = row["life"]["original"], row["life"]["earlier"]
        for tick in range(frame - 8, target["crash"] + 7):
            hold = 18 if tick == frame else 2
            image, draw = canvas(
                title,
                f"Road 606925     /     Game clock {tick / 20:.2f} s     /     Slow motion",
            )
            for x, label, cam, idx, role in zip(
                PANELS,
                ("Current driver", "Changed turn"),
                (control, trial),
                ("original_keys", "replacement_keys"),
                ("original", "earlier"),
            ):
                text(draw, x, 161, label, 29, INK, True)
                image.paste(cam.at(tick, 336), (x, 214))
                observed = row["window"][role][str(tick)]
                car = observed.get("car")
                if observed["scene"] == "racing" and car:
                    cx, cy = car[:2]
                    bx = max(0, min(204, cx - 26))
                    by = max(0, min(204, cy - 26))
                    detail = (
                        cam.at(tick, 256)
                        .crop((bx, by, bx + 52, by + 52))
                        .resize((164, 164), Image.Resampling.NEAREST)
                    )
                    image.paste(detail, (x + 363, 214))
                    text(draw, x + 363, 395, "Car detail", 19, MUTED)
                text(
                    draw,
                    x,
                    584,
                    keys_text(target[idx]),
                    25,
                    GREEN if role == "earlier" else INK,
                    True,
                )
            text(
                draw,
                42,
                661,
                f"Keys requested at {frame / 20:.2f} s. Each lasts 50 ms. The driver makes every other decision.",
                23,
                MUTED,
            )
            yield image.tobytes(), hold
        image, draw = canvas(
            f"Where life {target['life']} ended",
            "Each camera stops at its own crash or the two-minute finish.",
        )
        for x, cam, label, end in zip(
            PANELS, (control, trial), ("Current driver", "Changed turn"), (old, new)
        ):
            text(draw, x, 154, label, 29, INK, True)
            image.paste(cam.at(min(end["frame"], max(cam.frames)), 336), (x, 210))
            text(draw, x, 575, f"{end['points']} points", 35, GREEN, True)
            text(
                draw,
                x,
                633,
                f"{'Crashed' if end['crashed'] else 'Reached finish'} at {end['frame'] / 20:.2f} s",
                24,
                MUTED,
            )
        yield image.tobytes(), 38


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("work", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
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
        str(FPS),
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-threads",
        "2",
        "-preset",
        "veryfast",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        args.output,
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for image, hold in shots(args.work):
            for _ in range(hold):
                encoder.stdin.write(image)
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Could not encode the original race cameras")
