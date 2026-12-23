"""Show the four separately played conditions on the road with the first new crash."""

import subprocess
from argparse import ArgumentParser
from pathlib import Path

from edge_film import Camera, FPS, GREEN, HERE, INK, MUTED, PAPER, pair, read, text
from PIL import Image, ImageDraw


def first_life(v):
    return v["cards"][0] if v["cards"] else v["final"]


def film(root, out):
    road = "held1"
    first = read(HERE / "native.json")["roads"][road]
    primary = first["attempts"][first["selected"]]
    split = read(HERE / "split-results.json")
    assert first["complete"] and all(r["complete"] for r in split.values())
    modes = ("obstacles", "refills")
    runs = {
        mode: split[mode]["attempts"][split[mode]["selected"]]["trial"]
        for mode in modes
    }
    cameras = [
        Camera(root / first["selected"] / road / (road + "-" + r))
        for r in ("release", "trial")
    ]
    separate = [
        Camera(
            root
            / (("repeat-" if split[mode]["selected"] == "repeat" else "") + mode)
            / road
            / (road + "-trial")
        )
        for mode in modes
    ]
    full = [primary["release"], primary["trial"]]
    inputs = read(HERE / "separate-maps.json")
    frame = inputs["first_native_different_reply"]
    assert first["between_drivers"]["first_different_request"] == frame
    assert len(set(first["between_drivers"]["picture_at_request"])) == 1
    args = [
        "ffmpeg",
        "-v",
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
        "-c:v",
        "libx264",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(out),
    ]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as encoder:
        for i in range(28 * FPS):
            t = i / FPS
            canvas = Image.new("RGB", (960, 600), PAPER)
            d = ImageDraw.Draw(canvas)
            if t < 20:
                early = t < 10
                local = t if early else t - 10
                current = cameras if early else separate
                rows = full if early else [runs[n] for n in modes]
                heading = (
                    "Which filter changed the race?"
                    if early
                    else "Try each filter on its own"
                )
                sub = (
                    f"Road {first['seed']}. The first different steering reply came at {frame / 20:.2f} seconds."
                    if early
                    else "Two separately built notebooks. Each sees its own camera and chooses every move."
                )
                labels = (
                    ("Earlier notebook", "Both maps filtered")
                    if early
                    else ("Filter obstacles only", "Filter refills only")
                )
                if local < 5:
                    ticks = [
                        max(min(c.frames), frame - 6 + int(local * 8)) for c in current
                    ]
                    caps = ["Camera at the first changed turn"] * 2
                else:
                    ticks = [
                        (v["crash_frames"] or [max(c.frames)])[0]
                        for v, c in zip(rows, current, strict=True)
                    ]
                    caps = [
                        f"{first_life(v)} points at first crash"
                        if v["cards"]
                        else f"{first_life(v)} points at finish"
                        for v in rows
                    ]
                text(d, 35, 26, heading, 37, INK, True)
                text(d, 36, 82, sub, 20, MUTED)
                pair(canvas, d, current, ticks, labels, [None, None], caps)
                text(
                    d,
                    36,
                    550,
                    "Each camera stops at its first crash or at the end of its two-minute race.",
                    19,
                    INK,
                )
            else:
                text(d, 35, 27, "Four ways to read the same road", 37, INK, True)
                text(
                    d,
                    36,
                    81,
                    "Road 242189. The first life ends at a crash or the two-minute finish.",
                    20,
                    MUTED,
                )
                cols = (35, 400, 600, 785)
                for x, name in zip(
                    cols,
                    ("Camera filter", "First life", "Best life", "Crashes"),
                    strict=True,
                ):
                    text(d, x, 155, name, 24, GREEN, True)
                entries = (
                    ("No filter", full[0]),
                    ("Obstacles only", runs["obstacles"]),
                    ("Refills only", runs["refills"]),
                    ("Both", full[1]),
                )
                for j, (name, v) in enumerate(entries):
                    for x, s in zip(
                        cols,
                        (name, first_life(v), v["best"], len(v["cards"])),
                        strict=True,
                    ):
                        text(d, x, 220 + 65 * j, str(s), 26, INK, True)
                text(
                    d,
                    36,
                    546,
                    "All four variants returned 599 steering replies on this course.",
                    20,
                    INK,
                )
            encoder.stdin.write(canvas.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Unable to encode the individual filter comparison")


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    film(a.root.resolve(), a.output.resolve())
