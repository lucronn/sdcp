"""Render the paired local browser recordings with python3 -B film.py LAB OUTPUT_MP4."""

import argparse
from bisect import bisect_right
from functools import cache, lru_cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont


SIZE = (1408, 792)
CAMERA = (640, 400)
HZ = 20
FPS = 2 * HZ
FRAMES = 596
PAPER, INK, MUTED, LINE = "#f5f7fa", "#172639", "#526477", "#ccd5df"
BLUE = "#244fa4"
ROOT = Path(__file__).resolve().parents[2]
FONTS = ROOT / "demos/dashboard/fonts"
if not FONTS.is_dir():
    FONTS = ROOT / "site/fonts"


@cache
def font(size, display=False):
    face = "barlow-semibold.ttf" if display else "dm-sans.ttf"
    return ImageFont.truetype(str(FONTS / face), size)


@lru_cache(maxsize=8)
def picture(path):
    data = path.read_bytes()
    if sha256(data).hexdigest() != path.stem:
        raise ValueError(f"Changed camera image {path}")
    with Image.open(BytesIO(data)) as image:
        if image.size != CAMERA:
            raise ValueError(f"Unexpected viewport in {path}")
        return image.convert("RGB")


class Recording:
    def __init__(self, folder, result, game):
        manifest = (folder / "pictures.json").read_bytes()
        if sha256(manifest).hexdigest() != result["evidence"]["pictures.json"]:
            raise ValueError(f"Camera manifest differs from the comparison in {folder}")
        if any(result["failures"].values()) or result["seconds"] != 30:
            raise ValueError(f"Expected a clean 30-second recording in {folder}")
        self.images = {}
        for shot in json.loads(manifest):
            for seconds, key in shot["recent"]:
                self.images[round(seconds * HZ)] = folder / "pictures" / (key + ".jpg")
        if sorted(self.images) != list(range(1, FRAMES + 1)):
            raise ValueError(f"Incomplete camera in {folder}")

        self.start = result["opening"]["first_play_frame"]
        events = result["drops" if game == "drop" else "shots"]
        self.requests = [event["request"] for event in events]
        self.points = [event["first_lit"] for event in events if event["verified"]]
        if len(self.points) != result["verified"] or not set(self.points) <= self.images.keys():
            raise ValueError(f"Score cannot be matched to camera frames in {folder}")


def layout(game):
    page = Image.new("RGB", SIZE, PAPER)
    draw = ImageDraw.Draw(page)
    draw.text((48, 40), "SDCP   /   LOCAL BROWSER PRACTICE", BLUE, font(23, True), anchor="lm")
    draw.text((1360, 40), "30 s trials    ·    2× replay", MUTED, font(23), anchor="rm")
    title = "Drag the red ball onto the blue square" if game == "drop" else "Hit the moving red targets"
    draw.text((46, 96), title, INK, font(54, True), anchor="lm")
    draw.line((48, 146, 1360, 146), LINE, 2)
    draw.text((48, 190), "Previous agent", INK, font(33, True), anchor="lm")
    draw.text((720, 190), "Revised agent", BLUE, font(33, True), anchor="lm")
    draw.line((48, 710, 1360, 710), LINE, 2)
    return page


def frame(page, game, pair, index):
    image = page.copy()
    draw = ImageDraw.Draw(image)
    if game == "drop":
        goal, start, action = "8 placed", "Pressed Space", "drag"
    else:
        goal, start, action = "14 hits", "Clicked Play", "shot"

    for recording, left, color in zip(pair, (48, 720), (INK, BLUE), strict=True):
        image.paste(picture(recording.images[index]), (left, 232))
        points = bisect_right(recording.points, index)
        draw.text((left + 640, 188), f"{points} / {goal}", color, font(40, True), anchor="rm")
        status = "Start screen" if index < recording.start else start
        draw.text((left, 670), status, MUTED, font(25), anchor="lm")
        count = bisect_right(recording.requests, index)
        label = action if count == 1 else action + "s"
        draw.text((left + 640, 670), f"{count} {label} requested", color, font(25), anchor="rm")

    # Keep the shared clock running through every unchanged camera frame.
    draw.text((48, 750), f"Frame {index} / {FRAMES}", MUTED, font(23, True), anchor="lm")
    draw.line((232, 750, 1232, 750), LINE, 6)
    draw.line((232, 750, 232 + round(1000 * index / FRAMES), 750), BLUE, 6)
    draw.text((1360, 750), f"{index / HZ:.2f} s", INK, font(27, True), anchor="rm")
    return image


def replay(lab, game):
    report = json.loads((lab / "after" / game / "comparison.json").read_bytes())
    if report["game"] != game:
        raise ValueError(f"Wrong comparison for {game}")
    pair = (
        Recording(lab / "before" / game / "game", report["control"], game),
        Recording(lab / "after" / game / "game", report["candidate"], game),
    )
    page = layout(game)
    for index in range(1, FRAMES + 1):
        yield frame(page, game, pair, index)


def render(lab, output):
    # Publish only after both games decode and the encoder finishes.
    with TemporaryDirectory(dir=output.parent) as temp:
        video = Path(temp) / "paired.mp4"
        command = [
            "ffmpeg", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
            "-video_size", f"{SIZE[0]}x{SIZE[1]}", "-framerate", str(FPS), "-i", "-",
            "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", str(video),
        ]
        with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
            for game in ("drop", "aim"):
                for image in replay(lab, game):
                    encoder.stdin.write(image.tobytes())
            encoder.stdin.close()
            if encoder.wait():
                raise subprocess.CalledProcessError(encoder.returncode, command)
        video.replace(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    render(args.lab, args.output)
