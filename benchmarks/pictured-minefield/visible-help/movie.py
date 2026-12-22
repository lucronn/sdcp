"""Compare the two recorded players. Verify each encoded scene against its original pictures."""

import argparse
import json
import subprocess
from functools import lru_cache
from hashlib import sha256
from io import BytesIO

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from score import HERE, Game, Observer, load

WIDTH, HEIGHT, FPS = 960, 660, 10
SIDE, TOP, FOOT, LEFT = 416, 117, 541, (36, 508)
MOVIE = HERE / "visible-help.mp4"
MANIFEST = HERE / "film.json"
FONTS = HERE.parents[2] / "site/fonts"


@lru_cache(maxsize=10)
def font(size, bold=False):
    return ImageFont.truetype(
        str(FONTS / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size
    )


class Camera:
    def __init__(self, folder, observer, zoom):
        self.game = Game(folder)
        self.frames = {}
        self.counts = {}
        box = (208, 138, 355, 285) if zoom else (200, 130, 700, 630)
        for key, data in self.game.jpegs.items():
            view = observer.read(data)
            self.counts[key] = view.opened if view else None
            with Image.open(BytesIO(data)) as im:
                self.frames[key] = (
                    im.crop(box).resize((SIDE, SIDE), Image.Resampling.LANCZOS),
                    im.crop((200, 630, 700, 670)).resize(
                        (SIDE, 34), Image.Resampling.LANCZOS
                    ),
                )

    def sample(self, tick):
        key = self.game.clock[tick]
        return self.frames[key], self.counts[key]


def scene_ticks(scores, zoom):
    if zoom:
        return list(range(1, 128, 2)) + [1196] * 16
    last = max(
        (m["response"] or m["applied"] for score in scores for m in score["moves"]),
        default=1,
    )
    return list(range(1, min(max(101, last + 25), 1196) + 1, 5)) + [1196] * 20


def encode(scenes, pairs):
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{WIDTH}x{HEIGHT}",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-threads",
        "2",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        MOVIE,
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for scene, pair in zip(scenes, pairs, strict=True):
            for tick in scene["ticks"]:
                canvas = Image.new("RGB", (WIDTH, HEIGHT), "#192a29")
                draw = ImageDraw.Draw(canvas)

                def write(
                    x,
                    y,
                    label,
                    size,
                    bold=False,
                    anchor="la",
                    color="#f6f4e5",
                    pen=draw,
                ):
                    pen.text(
                        (x, y), label, font=font(size, bold), fill=color, anchor=anchor
                    )

                zoom = scene["name"] == "Calibration"
                title = "Two flags and a safe square" if zoom else scene["name"]
                write(36, 15, title, 31, True)
                clock = (
                    "Final picture  ·  59.8 s"
                    if tick == 1196
                    else f"{tick / 20:.1f} s   ·   " + ("1×" if zoom else "2.5×")
                )
                write(923, 26, clock, 18, anchor="ra", color="#bed3c2")
                draw.line((36, 63, 923, 63), fill="#4b635d")
                for x, cam, name in zip(
                    LEFT, pair, ("Clues alone", "Clues + help"), strict=True
                ):
                    (grid, footer), opened = cam.sample(tick)
                    write(x, 77, name, 24, True)
                    if opened is not None:
                        write(
                            x + SIDE,
                            84,
                            f"{opened} open",
                            17,
                            True,
                            anchor="ra",
                            color="#c6e889",
                        )
                    canvas.paste(grid, (x, TOP))
                    canvas.paste(footer, (x, FOOT))
                if zoom and tick >= 50:
                    note = (
                        "The two flags account for the 2. The square below it is safe."
                    )
                elif zoom and tick >= 28:
                    note = "The game places a red flag when the trial spends a hint."
                elif zoom:
                    note = "The corner 2 has three neighbors. This view shows the top-left nine squares."
                else:
                    note = "Both players saw the same starting board and had one game minute."
                write(36, 606, note, 21, color="#e2ebda")
                proc.stdin.write(canvas.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Encoding failed")


def check(scenes, pairs):
    meta = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=duration,width,height,nb_frames",
                "-of",
                "json",
                MOVIE,
            ]
        )
    )["streams"][0]
    count = sum(len(s["ticks"]) for s in scenes)
    assert (meta["width"], meta["height"], int(meta["nb_frames"])) == (
        WIDTH,
        HEIGHT,
        count,
    )
    assert abs(float(meta["duration"]) - count / FPS) < 0.01
    for scene, pair in zip(scenes, pairs, strict=True):
        for i in (0, len(scene["ticks"]) // 2, len(scene["ticks"]) - 1):
            frame = round(scene["start_s"] * FPS) + i
            data = subprocess.check_output(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-ss",
                    str(frame / FPS),
                    "-i",
                    MOVIE,
                    "-frames:v",
                    "1",
                    "-f",
                    "rawvideo",
                    "-pix_fmt",
                    "rgb24",
                    "-",
                ]
            )
            pixels = (
                np.frombuffer(data, np.uint8).reshape(HEIGHT, WIDTH, 3).astype(np.int16)
            )
            for x, cam in zip(LEFT, pair, strict=True):
                parts, _ = cam.sample(scene["ticks"][i])
                for target, y, h in zip(parts, (TOP, FOOT), (SIDE, 34), strict=True):
                    assert (
                        np.abs(
                            pixels[y : y + h, x : x + SIDE] - np.asarray(target)
                        ).mean()
                        < 5
                    )
    return count / FPS


def main(verify):
    observer = Observer(HERE)
    pairs = []
    scenes = []
    start = 0
    for name, baseline, trial in [
        ("Calibration", HERE.parent / "trial-b", HERE / "calibration"),
        ("Unseen board D", HERE / "incumbent-d", HERE / "trial-d"),
        ("Unseen board E", HERE / "incumbent-e", HERE / "trial-e"),
    ]:
        zoom = name == "Calibration"
        pair = tuple(Camera(folder, observer, zoom) for folder in (baseline, trial))
        pairs.append(pair)
        ticks = scene_ticks([load(f / "score.json") for f in (baseline, trial)], zoom)
        scenes.append({"name": name, "start_s": start / FPS, "ticks": ticks})
        start += len(ticks)
    if not verify:
        encode(scenes, pairs)
    duration = check(scenes, pairs)
    report = {
        "sha256": sha256(MOVIE.read_bytes()).hexdigest(),
        "duration": duration,
        "frames": start,
        "fps": FPS,
        "verified_areas": 36,
        "scenes": scenes,
    }
    if verify:
        assert load(MANIFEST) == report
    else:
        MANIFEST.write_text(json.dumps(report, indent=2) + "\n")
    print(duration, [(s["name"], s["start_s"]) for s in scenes])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    main(cli.parse_args().check)
