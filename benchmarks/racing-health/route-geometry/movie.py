"""Render two real stretches of the new road and the verified participant timings."""

import argparse
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "last-clear-turn"))
from film import Camera, FPS, GREEN, MUTED, PAPER, text


def steering(row):
    if row["tool"] == "sequence":
        steps = [
            "+".join(k.removeprefix("Arrow") for k in s["keys"])
            for s in row["params"]["steps"]
            if s["keys"]
        ]
        return " then ".join(steps) or "Release"
    if row["tool"] == "skip":
        return "Wait"
    return row["params"].get("key", row["tool"])


def display_change(pct):
    return f"{abs(pct):.1f}% " + ("less" if pct >= 0 else "more")


def clip(cameras, turns, start, stop, length):
    candidates = [
        begin
        for begin in range(start, stop - length, 4)
        if all(
            all(t in camera.frames for t in range(begin, begin + length))
            for camera in cameras
        )
    ]
    return max(
        candidates,
        key=lambda first: sum(
            row["tool"] == "sequence"
            for tick, row in turns.items()
            if first <= tick < first + length
        ),
    )


def render(root, output):
    result = json.loads((HERE / "results.json").read_bytes())
    run = root.name
    native = result["native"][run]
    linux = result["ubuntu"]
    cameras = [Camera(root / ("geometry-" + role)) for role in ("release", "trial")]
    turns = [
        {
            row["frame"]: row
            for row in map(
                json.loads, (cam.folder / "turns.jsonl").read_bytes().splitlines()
            )
        }
        for cam in cameras
    ]
    length = 8 * FPS
    starts = [
        clip(cameras, turns[0], 60, 1100, length),
        clip(cameras, turns[0], 1150, 2330, length),
    ]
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
        "-crf",
        "19",
        "-preset",
        "fast",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(output),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for frame in range(24 * FPS):
            image = Image.new("RGB", (1280, 720), PAPER)
            d = ImageDraw.Draw(image)
            if frame < 2 * length:
                case = frame // length
                tick = starts[case] + frame % length
                title = (
                    "The road changes. The search grid often repeats."
                    if case == 0
                    else "What did the shortcut save on this road?"
                )
                text(d, 48, 28, title, 43, bold=True)
                sub = (
                    "Both drivers read every obstacle. One remembers which positions the car can reach."
                    if case == 0
                    else "Median CPU is time spent choosing a move. Round trip includes getting the reply back."
                )
                text(d, 50, 94, sub, 24, MUTED)
                text(
                    d,
                    50,
                    142,
                    f"OFF LINE   /   Road 913713   /   Race clock {tick / FPS:.2f} s",
                    22,
                    GREEN,
                    True,
                )
                for i, (role, label) in enumerate(
                    (("release", "Released driver"), ("trial", "Cached search grid"))
                ):
                    x = 86 + i * 603
                    row = native["roles"][role]
                    text(d, x, 190, label, 31, bold=True)
                    image.paste(cameras[i].at(tick, 340), (x, 240))
                    if case == 0:
                        last = turns[i][tick - tick % 4]
                        text(d, x, 605, steering(last), 26, GREEN, True)
                        text(d, x, 651, "Steering reply at this decision", 21, MUTED)
                    else:
                        text(
                            d,
                            x,
                            602,
                            f"{row['cpu']['median']:.2f} ms CPU",
                            28,
                            GREEN,
                            True,
                        )
                        text(
                            d,
                            x,
                            649,
                            f"{row['gateway']['median']:.2f} ms round trip",
                            24,
                            MUTED,
                        )
            else:
                text(
                    d,
                    52,
                    35,
                    "Same recorded roads. Time the whole driver.",
                    43,
                    bold=True,
                )
                text(
                    d,
                    54,
                    108,
                    "Ubuntu CPU per 599-decision replay. Median of eight paired passes on each road.",
                    24,
                    MUTED,
                )
                for x, label in [
                    (62, "Practice road"),
                    (542, "Released"),
                    (877, "Cached grid"),
                ]:
                    text(d, x, 184, label, 26, MUTED, True)
                for i, (name, row) in enumerate(linux["timed"].items()):
                    y = 242 + 63 * i
                    text(d, 62, y, "Road " + name.removeprefix("height"), 33, bold=True)
                    for j, role in enumerate(("release", "trial")):
                        text(
                            d,
                            542 + 335 * j,
                            y,
                            f"{row['median_ms'][role]:,.1f} ms",
                            30,
                            bold=True,
                        )
                d.line((61, 508, 1190, 508), fill=MUTED, width=2)
                text(
                    d,
                    62,
                    541,
                    display_change(linux["saving_pct"])
                    + " decision CPU across the four roads.",
                    34,
                    GREEN,
                    True,
                )
                text(
                    d,
                    62,
                    613,
                    f"{native['controls']['matched']:,} matching replies and {native['pictures']['matched']:,} matching pictures in the new race.",
                    26,
                )
                text(
                    d,
                    62,
                    667,
                    "Original organizer practice recordings. Full clocks and both notebooks are public.",
                    21,
                    MUTED,
                )
            encoder.stdin.write(image.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Movie encoding failed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("race", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    render(args.race, args.output)
