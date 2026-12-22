"""Render and check the two organizer cameras against their original JPEGs."""

import argparse
import json
import subprocess
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from check_finish import Game, HERE, PARENT

WIDTH, HEIGHT, FPS = 1080, 720, 10
LEFT, TOP, SIDE = (24, 552), 113, (504, 520)
CROP = (145, 70, 775, 720)
MOVIE = HERE / "last-flag.mp4"
FONTS = HERE.parents[2] / "site/fonts"


@lru_cache(maxsize=12)
def font(size, bold=False):
    return ImageFont.truetype(str(FONTS / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size)


class Camera:
    def __init__(self, folder):
        self.game = Game(folder)

    @lru_cache(maxsize=128)
    def picture(self, key):
        with Image.open(BytesIO(self.game.jpegs[key])) as image:
            return image.convert("RGB").crop(CROP).resize(SIDE, Image.Resampling.LANCZOS)

    def at(self, tick):
        return self.picture(self.game.clock[tick])


def render(ticks, cameras, captions):
    command = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo",
               "-pix_fmt", "rgb24", "-s", f"{WIDTH}x{HEIGHT}", "-r", str(FPS), "-i", "-",
               "-an", "-c:v", "libx264", "-threads", "2", "-crf", "17", "-pix_fmt", "yuv420p",
               "-movflags", "+faststart", str(MOVIE)]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as process:
        for tick in ticks:
            image = Image.new("RGB", (WIDTH, HEIGHT), "#162a2a")
            draw = ImageDraw.Draw(image)
            draw.text((24, 14), "What happens after the last flag?", font=font(34, True), fill="#ffffff")
            draw.text((1056, 28), f"{tick/20:.1f} game seconds", font=font(21), fill="#d1e2df", anchor="ra")
            for x, camera, label in zip(LEFT, cameras, ("Released player", "Flag-button test"), strict=True):
                draw.text((x, 76), label, font=font(23, True), fill="#f4f4e9")
                image.paste(camera.at(tick), (x, TOP))
            caption = next(c["text"] for c in reversed(captions) if c["tick"] <= tick)
            draw.text((24, 658), caption, font=font(23), fill="#f4f4e9")
            process.stdin.write(image.tobytes())
        process.stdin.close()
        if process.wait() != 0:
            raise RuntimeError("FFmpeg could not encode the comparison")


def verify(ticks, cameras, sample_indices):
    n = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=nb_frames", "-of", "csv=p=0", str(MOVIE)])
    assert int(n) == len(ticks)
    for i in sample_indices:
        data = subprocess.check_output(["ffmpeg", "-loglevel", "error", "-ss", str(i / FPS),
            "-i", str(MOVIE), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"])
        pixels = np.frombuffer(data, np.uint8).reshape(HEIGHT, WIDTH, 3).astype(np.int16)
        for x, camera in zip(LEFT, cameras, strict=True):
            observed = pixels[TOP:TOP+SIDE[1], x:x+SIDE[0]]
            assert np.abs(observed - np.asarray(camera.at(ticks[i]))).mean() < 4


def run(check):
    result = json.loads((HERE / "result.json").read_bytes())
    captions = json.loads((HERE / "captions.json").read_bytes())
    cameras = (Camera(PARENT / "trial-d"), Camera(HERE / "first"))
    transitions = [event["tick"] for event in result["timeline"]]
    # Show the original solve, then real-time play from the last safe square.
    final = max(transitions) + 20
    ticks = list(range(1, 495, 16)) + list(range(496, min(1196, final) + 1, 2)) + [1196] * 28
    samples = sorted({0, len(ticks) - 1, *(next(i for i,t in enumerate(ticks) if t >= e) for e in transitions)})
    if not check:
        render(ticks, cameras, captions)
    verify(ticks, cameras, samples)
    manifest = dict(sha256=sha256(MOVIE.read_bytes()).hexdigest(), fps=FPS, frames=len(ticks),
                    duration_s=len(ticks)/FPS, verified_camera_pairs=len(samples))
    target = HERE / "film.json"
    if check:
        assert manifest == json.loads(target.read_bytes())
    else:
        target.write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(manifest))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    run(cli.parse_args().check)
