"""Show the original race camera and the first steering disagreement on that same picture."""

from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FONTS = HERE.parents[2] / "site/fonts"
W, H, FPS = 1140, 650, 20
PAPER, INK, MUTED, GREEN, AMBER = "#f8f6ed", "#13352f", "#466058", "#006e56", "#96500f"


@lru_cache(maxsize=24)
def font(size, bold=False):
    return ImageFont.truetype(
        str(FONTS / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size
    )


def lines(path):
    return [json.loads(x) for x in path.read_bytes().splitlines()]


def name(keys):
    return "+".join(k.removeprefix("Arrow").upper() for k in keys) if keys else "WAIT"


def next_four(action):
    tool, params = action
    if tool == "sequence":
        keys = [
            name(s.get("keys", []))
            for s in params["steps"]
            for _ in range(s.get("duration_frames", 0))
        ]
        return (keys + ["WAIT"] * 4)[:4]
    if tool == "skip":
        return ["KEEP"]
    return [params["key"].upper() if tool == "press_key" else tool.upper()]


def strip(pen, y, title, keys, color):
    pen.text((520, y), title, font=font(24, True), fill=INK)
    for i, key in enumerate(keys):
        x = 521 + 141 * i
        fill = "#e1e6df" if key == "WAIT" else color
        pen.rounded_rectangle((x, y + 43, x + 126, y + 91), 5, fill=fill)
        pen.text(
            (x + 63, y + 67),
            key,
            font=font(19, True),
            fill=MUTED if key == "WAIT" else "white",
            anchor="mm",
        )


def film(camera, exact, diagnostic, output):
    original = [
        r for r in lines(exact / "comparisons.jsonl") if r["game"] == "off_line"
    ]
    altered = [
        r for r in lines(diagnostic / "comparisons.jsonl") if r["game"] == "off_line"
    ]
    if not all(r["matches"] for r in original):
        raise ValueError("The full replay does not match this native race")
    records = {
        r["frame"]: (r, d)
        for r, d in zip(original, altered, strict=True)
        if r["frame"] == d["frame"] and r["image"] == d["image"]
    }
    assert len(records) == len(original)
    first = next(frame for frame, (r, d) in records.items() if not d["matches"])
    race = camera / "games/off_line"
    contexts = {r["frame"]: r["fields"] for r in lines(race / "camera-requests.jsonl")}
    frames = sorted(records)
    counts = sum(r["matches"] for r in altered), len(original)
    output.parent.mkdir(parents=True, exist_ok=True)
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
        f"{W}x{H}",
        "-r",
        str(FPS),
        "-i",
        "pipe:0",
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(output),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as proc:
        for tick in range(16 * FPS):
            t = tick / FPS
            canvas = Image.new("RGB", (W, H), PAPER)
            pen = ImageDraw.Draw(canvas)
            if t < 12:
                frame = frames[min(len(frames) - 1, tick // 5)]
                frame = min(frame, first)
                row, changed = records[frame]
                pen.text(
                    (25, 20),
                    "Same race. Same picture. Different steering.",
                    font=font(42, True),
                    fill=INK,
                )
                pen.text(
                    (27, 89),
                    f"Mac race at {frame / 20:.2f} s   ·   one steering tick is 50 ms",
                    font=font(24),
                    fill=MUTED,
                )
                path = race / "pictures" / (row["image"] + ".jpg")
                assert sha256(path.read_bytes()).hexdigest() == row["image"]
                with Image.open(path) as im:
                    photo = im.convert("RGB")
                    photo.thumbnail((467, 463), Image.Resampling.LANCZOS)
                    canvas.paste(photo, (24 + (467 - photo.width) // 2, 153))
                program = contexts[frame]["program"]
                planned = [
                    name(
                        next(
                            (
                                s["keys"]
                                for s in program
                                if s["start_frame"] <= f < s["end_frame"]
                            ),
                            [],
                        )
                    )
                    for f in range(frame, frame + 4)
                ]
                strip(pen, 151, "Steering already scheduled", planned, "#456e62")
                strip(
                    pen,
                    289,
                    "Next request with the full observation",
                    next_four(row["replay"]),
                    GREEN,
                )
                strip(
                    pen,
                    427,
                    "Next request with the queue removed",
                    next_four(changed["replay"]),
                    AMBER,
                )
                if frame == first:
                    pen.text(
                        (521, 559),
                        "First disagreement",
                        font=font(22, True),
                        fill=AMBER,
                    )
                pen.text(
                    (28, 613), "Original decision pictures", fill=MUTED, font=font(19)
                )
            else:
                pen.text(
                    (32, 37),
                    "Could the notebook repeat its own race?",
                    font=font(44, True),
                    fill=INK,
                )
                pen.text(
                    (35, 121),
                    "Same recorded pictures and input receipts. Only the queued steering changed.",
                    font=font(23),
                    fill=MUTED,
                )
                for i, (label, value, color) in enumerate(
                    (
                        ("Queued steering removed", counts[0], AMBER),
                        ("Original observation", counts[1], GREEN),
                    )
                ):
                    y = 218 + i * 130
                    pen.text((38, y), label, font=font(29, True), fill=INK)
                    pen.text(
                        (1096, y),
                        f"{value} / {counts[1]} matched",
                        font=font(30, True),
                        fill=INK,
                        anchor="ra",
                    )
                    pen.rounded_rectangle(
                        (38, y + 57, 38 + round(1058 * value / counts[1]), y + 80),
                        5,
                        fill=color,
                    )
                pen.text(
                    (37, 531),
                    "Each replay ran the original notebook through the organizer's prediction endpoint.",
                    font=font(23),
                    fill=MUTED,
                )
            proc.stdin.write(canvas.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Film encoder failed")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("camera", "exact", "diagnostic", "output"):
        cli.add_argument(arg, type=Path)
    a = cli.parse_args()
    film(a.camera, a.exact, a.diagnostic, a.output)
