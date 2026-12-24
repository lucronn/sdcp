"""Render the original organizer cameras at the first recognition and its outcome."""

import argparse
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FONTS = HERE.parents[2] / "site/fonts"


class Camera:
    def __init__(self, race):
        self.folder = race / "pictures"
        self.frames = {}
        for line in (race / "packets.jsonl").read_bytes().splitlines():
            for seconds, key in json.loads(line)["frames"]:
                self.frames[round(seconds * 20)] = key

    @lru_cache(maxsize=32)
    def picture(self, frame):
        key = self.frames[frame]
        data = (self.folder / (key + ".jpg")).read_bytes()
        if sha256(data).hexdigest() != key:
            raise ValueError(f"Original camera differs at frame {frame}")
        with Image.open(BytesIO(data)) as raw:
            assert raw.size == (640, 640)
            return raw.convert("RGB").resize((426, 426), Image.Resampling.LANCZOS)


@lru_cache(maxsize=None)
def font(size, bold=False):
    return ImageFont.truetype(
        str(FONTS / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size
    )


def draw_frame(title, caption, labels, pictures, ticks, lines):
    image = Image.new("RGB", (1000, 634), "#131c20")
    draw = ImageDraw.Draw(image)

    def put(x, y, text, size, color="#f4f0e4", bold=False):
        draw.text((x, y), text, font=font(size, bold), fill=color)

    put(49, 16, title, 31, bold=True)
    put(50, 60, caption, 19, "#d2d8d7")
    for x, label, picture, tick, line in zip(
        (50, 524), labels, pictures, ticks, lines, strict=True
    ):
        put(x, 99, label, 20, "#9bdfd1", True)
        stamp = f"{tick / 20:.2f} s"
        draw.text((x + 426, 100), stamp, font=font(18), fill="#d2d8d7", anchor="ra")
        image.paste(picture, (x, 132))
        put(x, 573, line, 17)
    return image


def render(root, target, road="corner2"):
    result = json.loads((HERE / "measurements.json").read_bytes())["games"][road]
    event = result["first_change"]
    if not event:
        raise ValueError(
            "Choose a road with verified live recognition and a changed control"
        )
    roles = ("release", "trial")
    camera = {role: Camera(root / road / (road + "-" + role)) for role in roles}
    first, second = event["earlier_frame"], event["frame"]
    controls = event["accepted_keys"]

    def wording(role):
        keys = [key for step in controls[role] for key in step]
        return " + ".join(dict.fromkeys(key.removeprefix("Arrow") for key in keys))

    def finish(role):
        row = result[role]
        return f"{len(row['cards'])} crashes   /   {row['best']} best   /   {row['total']} total"

    target.parent.mkdir(parents=True, exist_ok=True)
    args = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pixel_format",
        "rgb24",
        "-video_size",
        "1000x634",
        "-framerate",
        "20",
        "-i",
        "-",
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
        str(target),
    ]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as proc:

        def show(title, caption, labels, cameras, ticks, lines):
            pictures = [
                cam.picture(tick) for cam, tick in zip(cameras, ticks, strict=True)
            ]
            proc.stdin.write(
                draw_frame(title, caption, labels, pictures, ticks, lines).tobytes()
            )

        try:
            trial = camera["trial"]
            ordered = tuple(camera.values())
            for index in range(100):
                offset = min(0, -31 + index // 2)
                show(
                    "The driver saw this approach twice.",
                    "The car, obstacles and queued steering matched across two observations.",
                    ("First life", "After the first crash"),
                    (trial, trial),
                    (first + offset, second + offset),
                    (
                        "This approach preceded a crash.",
                        "The driver recognizes it on the next life.",
                    ),
                )
            for index in range(120):
                tick = second - 8 + min(index, 100) // 2
                show(
                    "On the second visit, it changed direction.",
                    f"Both players saw the same picture at {second / 20:.2f} s. These are their live cameras.",
                    ("Released player", "Player with crash memory"),
                    ordered,
                    (tick, tick),
                    tuple("Steered " + wording(role).lower() + " at the split." for role in roles),
                )
            for index in range(90):
                tick = 2396 - max(0, 29 - index // 2)
                show(
                    "Two minutes on the same road.",
                    "Total includes the points on each crash card and the final dashboard.",
                    ("Released player", "Player with crash memory"),
                    ordered,
                    (tick, tick),
                    tuple(finish(role) for role in roles),
                )
        finally:
            proc.stdin.close()
        if proc.wait() != 0:
            raise RuntimeError("FFmpeg did not finish the replay")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("evidence", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    render(args.evidence, args.output)
