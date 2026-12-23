"""Cut the two native participant cameras at the refill, the first crash and the finish."""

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
DURATION = 37
SIDES = (48, 525)


def cameras(root, name, row):
    group = "repeat" if "repeat" in row["clocks"] else "roads"
    return [
        Camera(root / group / name / (name + "-" + role))
        for role in ("release", "trial")
    ]


def render(root, target):
    data = json.loads((HERE / "results.json").read_bytes())
    road, fresh = data["target"], data["fresh"]
    cam = cameras(root, "descent2", road)
    compare_name = next(iter(fresh["improved"] or fresh["changed"]), None)
    if compare_name is None:
        crashed = {
            n: len(r["trial"]["crash_frames"])
            for n, r in fresh["roads"].items()
            if r["complete"] and r["trial"]["crash_frames"]
        }
        compare_name = max(crashed, key=crashed.get, default=None)
    compare = fresh["roads"].get(compare_name)
    other = cameras(root, compare_name, compare) if compare else None
    trip = road["excursions"][0] if road["excursions"] else None
    target_score = road["trial"]["final"]
    old, new = [fresh["totals"][k] for k in ("release", "trial")]
    ffmpeg = [
        "ffmpeg",
        "-loglevel",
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
        str(target),
    ]
    with subprocess.Popen(ffmpeg, stdin=subprocess.PIPE) as encoder:
        for index in range(DURATION * FPS):
            t = index / FPS
            img = Image.new("RGB", (960, 600), PAPER)
            draw = ImageDraw.Draw(img)
            if t < 27:
                current = cam
                if t < 10:
                    tick = min(880, 844 + int(max(t - 0.7, 0) * 4.8))
                    title = "Approaching two refills"
                    sub = "Same practice road. Same camera until the steering changes."
                    footer = "The blue squares refill the car. Leaving the center stripe costs energy."
                elif t < 18:
                    tick = min(918, 869 + int((t - 10) * 7))
                    title = (
                        "Two refills in 0.20 seconds"
                        if trip and len(trip["pickups"]) == 2
                        else "The first crash"
                    )
                    sub = (
                        "On the right, the candidate steers toward the farther square."
                    )
                    n = sum(e["frame"] <= tick for e in trip["pickups"]) if trip else 0
                    footer = f"Refills collected on the right   {n} of 2.   The original car crashes at {road['release']['crash_frames'][0] / 20:.2f} s."
                elif t < 23 or not compare:
                    tick = min(2396, 2316 + int((t - 18) * 19))
                    title = "At the two-minute limit"
                    sub = "Both cameras are synchronized to the organizer’s game clock."
                    footer = (
                        f"Original crash scores   {', '.join(map(str, road['release']['cards']))}.   "
                        f"Candidate finish   {target_score}."
                    )
                else:
                    current = other
                    at = compare["comparison"]["first_different_request"]
                    if at is None:
                        at = compare["trial"]["crash_frames"][0]
                        title = "Both cars still crash here"
                        sub = f"Fresh road {compare['seed']}. The first crash comes at {at / 20:.2f} s."
                    else:
                        title = "Where a fresh road changed"
                        sub = f"Practice road {compare['seed']}. First different steering at {at / 20:.2f} s."
                    tick = max(4, min(2396, at - 8 + int((t - 23) * 9)))
                    footer = f"Best score on this road   {compare['release']['best']} original, {compare['trial']['best']} candidate."
                text(draw, 46, 22, title, 40, INK, True)
                text(draw, 48, 80, sub, 20, MUTED)
                for x, camera, label in zip(
                    SIDES, current, ("Selected driver", "Refill candidate")
                ):
                    text(draw, x, 124, label, 23, GREEN, True)
                    board = camera.at(tick, 350).copy()
                    if current is cam and t < 14 and trip:
                        start = trip["frame"]
                        if start <= tick <= start + 30:
                            speed = road["trial"]["decisions"]["events"][0]["speed"]
                            for box, event in zip(trip["squares"], trip["pickups"]):
                                if (
                                    label == "Refill candidate"
                                    and tick >= event["frame"]
                                ):
                                    continue
                                left, top, right, bottom = box
                                dy = (tick - start) * speed
                                ImageDraw.Draw(board).rectangle(
                                    (
                                        (left - 2) * 350 / 256,
                                        (top + dy - 2) * 350 / 256,
                                        (right + 2) * 350 / 256,
                                        (bottom + dy + 2) * 350 / 256,
                                    ),
                                    outline="#2266ad",
                                    width=2,
                                )
                    img.paste(board, (x, 164))
                text(draw, 48, 527, f"Game clock   {tick / 20:.2f} s", 20, INK, True)
                text(draw, 48, 570, footer, 18, MUTED)
            else:
                tested = old["decisions"] // 599
                text(draw, 48, 45, f"{tested} fresh roads", 44, INK, True)
                text(
                    draw,
                    49,
                    117,
                    "Each notebook drove the same two minutes on each road.",
                    23,
                    MUTED,
                )
                for x, label in zip(
                    (50, 515, 715), ("Measured result", "Selected", "Candidate")
                ):
                    text(draw, x, 203, label, 22, GREEN, True)
                for idx, (label, a, b) in enumerate(
                    (
                        ("Combined best scores", old["best"], new["best"]),
                        ("Crashes", old["crashes"], new["crashes"]),
                    )
                ):
                    y = 263 + idx * 68
                    for x, item in zip((50, 515, 715), (label, f"{a:,}", f"{b:,}")):
                        text(draw, x, y, item, 29, INK, True)
                text(
                    draw,
                    50,
                    438,
                    f"{len(fresh['changed'])} roads with different steering. "
                    f"{len(fresh['improved'])} improved.",
                    25,
                    INK,
                )
                text(
                    draw,
                    50,
                    527,
                    "Scores come from the visible practice game.",
                    20,
                    MUTED,
                )
            encoder.stdin.write(img.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("ffmpeg failed")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("recordings", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    render(args.recordings, args.output)
