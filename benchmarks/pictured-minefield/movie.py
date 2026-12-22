"""Render a side-by-side from the original camera clock and verify the encoded boards."""

import argparse
import json
import subprocess
import tarfile
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from verify import cells

HERE = Path(__file__).resolve().parent
FONTS = HERE.parents[1] / "site/fonts"
WIDTH, HEIGHT, FPS = 960, 624, 10
SIDE, TOP, LEFT = 416, 129, (38, 506)
CROP = (200, 130, 700, 630)
CLIP = HERE / "minefield.mp4"
MANIFEST = HERE / "film.json"


class Recording:
    def __init__(self, folder):
        self.tiles = {}
        self.score = json.loads((folder / "score.json").read_bytes())
        with tarfile.open(folder / "game.tar.gz") as archive:
            observations = json.load(archive.extractfile("pictures.json"))
            self.clock = {
                round(t * 20): key for row in observations for t, key in row["recent"]
            }
            self.jpegs = {
                key: archive.extractfile("pictures/" + key + ".jpg").read()
                for key in set(self.clock.values())
            }

    def tile(self, key):
        data = self.jpegs[key]
        assert sha256(data).hexdigest() == key
        state = cells(data)
        with Image.open(BytesIO(data)) as image:
            tile = image.crop(CROP).resize((SIDE, SIDE), Image.Resampling.LANCZOS)
        opened = None if state is None else sum(type(c) is int for c in state)
        return tile, opened

    def at(self, tick):
        key = self.clock[tick]
        if key not in self.tiles:
            self.tiles[key] = self.tile(key)
        return self.tiles[key]


def segments(recordings):
    scenes = []
    total = 0
    for board in "abc":
        score = recordings[board][1].score
        # Two game seconds per second of film until the last visible reveal.
        last = max(
            [c["revealed_at_frame"] or c["applied"] for c in score["clicks"]], default=1
        )
        ticks = list(range(1, min(max(last + 34, 117), 1196) + 1, 4))
        ticks += [1196] * 28
        scenes.append({"board": board, "start_s": total / FPS, "ticks": ticks})
        total += len(ticks)
    return scenes


@lru_cache(maxsize=12)
def font(size, bold):
    return ImageFont.truetype(
        str(FONTS / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size=size
    )


def render(board, pair, tick):
    canvas = Image.new("RGB", (WIDTH, HEIGHT), "#162421")
    draw = ImageDraw.Draw(canvas)

    def label(x, y, message, size, color, bold=False):
        draw.text((x, y), message, font=font(size, bold), fill=color)

    name = "Calibration" if board == "a" else "Unseen board " + board.upper()
    label(36, 13, name, 32, "#f7f6e8", True)
    time = (
        "Final picture  ·  59.8 s"
        if tick == 1196
        else f"Game clock  {tick / 20:.1f} s   ·   2×"
    )
    draw.text((922, 29), time, font=font(19, False), fill="#bbcfbf", anchor="ra")
    draw.line((36, 69, 924, 69), fill="#52685e", width=1)
    for x, recording, title in zip(
        LEFT, pair, ("Released player", "Clue-reading trial"), strict=True
    ):
        tile, opened = recording.at(tick)
        label(x, 83, title, 23, "#f7f6e8", True)
        if opened is not None:
            draw.text(
                (x + SIDE, 91),
                f"{opened} open",
                font=font(18, True),
                fill="#b9e2aa",
                anchor="ra",
            )
        canvas.paste(tile, (x, TOP))
    trial = pair[1].score
    if (
        tick == 1196
        and trial["final_constraints"]
        and trial["final_constraints"]["certain_safe"] == 0
    ):
        caption = "No remaining square could be proved safe."
    elif board == "a":
        caption = (
            "After the opening guess, every click needs proof from the visible numbers."
        )
    elif board == "b":
        caption = "A 2 in the corner means two of its three neighbors hide mines."
    else:
        caption = "A different practice seed produced the same visible opening."
    label(38, 567, caption, 23, "#e5eadc")
    return canvas


def main(check):
    pairs = {
        b: [Recording(HERE / (role + "-" + b)) for role in ("release", "trial")]
        for b in "abc"
    }
    scenes = segments(pairs)
    timeline = [(scene["board"], tick) for scene in scenes for tick in scene["ticks"]]
    if not check:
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
            str(CLIP),
        ]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
            for board, tick in timeline:
                proc.stdin.write(render(board, pairs[board], tick).tobytes())
            proc.stdin.close()
            if proc.wait():
                raise RuntimeError("Video encoder failed")
    probe = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=width,height,duration,nb_frames",
                "-of",
                "json",
                CLIP,
            ]
        )
    )["streams"][0]
    assert (probe["width"], probe["height"], int(probe["nb_frames"])) == (
        WIDTH,
        HEIGHT,
        len(timeline),
    )
    assert abs(float(probe["duration"]) - len(timeline) / FPS) < 0.01
    # Compare decoded film pixels with nine actual organizer pictures on each side.
    for scene in scenes:
        start = round(scene["start_s"] * FPS)
        for offset in (0, (len(scene["ticks"]) - 28) // 2, len(scene["ticks"]) - 1):
            frame = start + offset
            raw = subprocess.check_output(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-ss",
                    str(frame / FPS),
                    "-i",
                    CLIP,
                    "-frames:v",
                    "1",
                    "-f",
                    "rawvideo",
                    "-pix_fmt",
                    "rgb24",
                    "-",
                ]
            )
            image = (
                np.frombuffer(raw, np.uint8).reshape(HEIGHT, WIDTH, 3).astype(np.int16)
            )
            for x, recording in zip(LEFT, pairs[scene["board"]], strict=True):
                original, _ = recording.at(scene["ticks"][offset])
                delta = np.abs(
                    image[TOP : TOP + SIDE, x : x + SIDE] - np.asarray(original)
                )
                if np.mean(delta) >= 5:
                    raise ValueError(
                        f"Encoded board differs at frame {frame} (mean RGB error {np.mean(delta):.2f})"
                    )
    report = {
        "sha256": sha256(CLIP.read_bytes()).hexdigest(),
        "fps": FPS,
        "duration_s": len(timeline) / FPS,
        "panels_checked": 18,
        "scenes": scenes,
    }
    if check:
        assert report == json.loads(MANIFEST.read_bytes())
    else:
        MANIFEST.write_text(json.dumps(report, indent=2) + "\n")
    print("Checked 18 original panels across", report["duration_s"], "seconds of film.")
    print([(s["board"], s["start_s"]) for s in scenes])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    main(parser.parse_args().check)
