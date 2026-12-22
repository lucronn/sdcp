"""Condense the two full games on a common clock and show the pictured survival evidence."""

import argparse
import json
import subprocess
from bisect import bisect_right
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FONTS = HERE.parents[1] / "site/fonts"
BG, WHITE, DIM, GREEN = "#132129", "#f0f5f3", "#b2c4ca", "#b1e3b8"
SIZE = (1440, 748)
FPS = 20
ROLES = ("previous", "revised")
POSITIONS = (30, 739)
TITLES = ("Previous notebook", "Mining revision")


@lru_cache
def font(size, bold=False):
    return ImageFont.truetype(
        str(FONTS / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size
    )


def clock(seconds):
    if seconds is None:
        return "Unread"
    whole = int(seconds)
    return f"{whole // 60}:{whole % 60:02d}"


class Camera:
    def __init__(self, folder, score):
        self.folder = folder
        self.score = score
        packets = json.loads((folder / "pictures.json").read_bytes())
        self.frames = {
            round(t * 20): key for row in packets for t, key in row["recent"]
        }
        self.ticks = sorted(self.frames)
        self.segments = [s["start"] for s in score["segments"]]
        self.payments = sorted(
            p["observed_frame"] for p in score["purchases"] if p["recipe"] == "power"
        )

    def picture(self, key):
        with Image.open(self.folder / "pictures" / (key + ".jpg")) as im:
            return im.convert("RGB")

    def image_at(self, tick):
        idx = bisect_right(self.ticks, tick) - 1
        return self.picture(self.frames[self.ticks[max(0, idx)]])

    def observations(self, tick):
        idx = bisect_right(self.segments, tick) - 1
        if idx < 0 or tick > self.ticks[-1]:
            return "No picture at this time"
        item = self.score["segments"][idx]
        if item["scene"] == "battle":
            return f"Current battle  {clock((tick - item['start']) / 20)}"
        return {"dialog": "Result screen", "menu": "Menu"}.get(
            item["scene"], "View unconfirmed"
        )


def render(root, out):
    results = json.loads((HERE / "results.json").read_bytes())
    cameras = [Camera(root / role, results[role]) for role in ROLES]
    cues = {"start": 0}
    length = 0
    args = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1440x748",
        "-r",
        "20",
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(out),
    ]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as encoder:

        def hold(card, seconds):
            nonlocal length
            raw = card.tobytes()
            for _ in range(round(seconds * FPS)):
                encoder.stdin.write(raw)
                length += 1

        base = Image.new("RGB", SIZE, BG)
        pen = ImageDraw.Draw(base)
        pen.text(
            (28, 21),
            "Does mining keep the base alive?",
            fill=WHITE,
            font=font(46, True),
        )
        pen.text(
            (30, 92),
            "Same game, instructions and seed   /   20× game speed",
            fill=DIM,
            font=font(24),
        )
        for x, title, color in zip(POSITIONS, TITLES, (WHITE, GREEN), strict=True):
            pen.text((x, 156), title, fill=color, font=font(30, True))
        budget = max(c.ticks[-1] for c in cameras)
        for tick in [*range(1, budget, 20), budget]:
            frame = base.copy()
            pen = ImageDraw.Draw(frame)
            pen.text(
                (1410, 92),
                f"Game clock   {clock(tick / 20)}",
                fill=WHITE,
                anchor="ra",
                font=font(27, True),
            )
            for x, camera in zip(POSITIONS, cameras, strict=True):
                if tick <= camera.ticks[-1]:
                    frame.paste(
                        camera.image_at(tick).resize(
                            (672, 378), Image.Resampling.LANCZOS
                        ),
                        (x, 212),
                    )
                pen.text(
                    (x, 615), camera.observations(tick), fill=WHITE, font=font(27, True)
                )
                pen.text(
                    (x, 670),
                    f"Total generators bought   {bisect_right(camera.payments, tick)}",
                    fill=DIM,
                    font=font(24),
                )
            encoder.stdin.write(frame.tobytes())
            length += 1
        cues["pictures"] = round(length / FPS, 2)
        evidence = Image.new("RGB", SIZE, BG)
        pen = ImageDraw.Draw(evidence)
        pen.text(
            (30, 25),
            "The pictures behind the survival times",
            fill=WHITE,
            font=font(46, True),
        )
        for x, title, c in zip(POSITIONS, TITLES, cameras, strict=True):
            score = c.score
            best = score["best_hud"]
            dialogs = score["dialog_readings"]
            pen.text((x, 133), title, fill=WHITE, font=font(30, True))
            if dialogs:
                witness = max(
                    dialogs,
                    key=lambda s: (s["card"]["duration_s"], s["end"] - s["start"]),
                )
                pic = c.picture(witness["first_picture"])
                box = tuple(
                    round(z * v)
                    for z, v in zip(
                        (0.28, 0.24, 0.72, 0.72),
                        (pic.width, pic.height) * 2,
                        strict=True,
                    )
                )
                view = pic.crop(box)
                view.thumbnail((665, 365), Image.Resampling.LANCZOS)
                caption = "Printed defeat clock   " + clock(
                    witness["card"]["duration_s"]
                )
                tick = witness["start"]
            elif best:
                view = c.picture(best["last_picture"]).resize(
                    (672, 378), Image.Resampling.LANCZOS
                )
                caption = "Last picture of the longest observed battle"
                tick = best["end"]
            else:
                view = c.image_at(c.ticks[-1]).resize(
                    (672, 378), Image.Resampling.LANCZOS
                )
                caption = "Last delivered picture"
                tick = c.ticks[-1]
            evidence.paste(
                view, (x + (672 - view.width) // 2, 213 + (378 - view.height) // 2)
            )
            pen.text((x, 607), caption, fill=DIM, font=font(22, True))
            pen.text(
                (x, 665), "Game clock   " + clock(tick / 20), fill=WHITE, font=font(24)
            )
        hold(evidence, 5.0)
        cues["results"] = round(length / FPS, 2)
        card = Image.new("RGB", SIZE, BG)
        pen = ImageDraw.Draw(card)
        pen.text((28, 23), "What each base survived", fill=WHITE, font=font(48, True))
        for x, title in zip((1008, 1388), ("Previous", "Revision"), strict=True):
            pen.text((x, 150), title, anchor="ra", fill=DIM, font=font(28))
        for i, (label, key) in enumerate(
            (
                ("Longest stretch showing the battle", "best_hud_s"),
                ("Best time on a defeat screen", "best_printed_s"),
                ("Generators paid for", "generators"),
                ("Verified excavations", "excavations"),
            )
        ):
            y = 225 + i * 84
            pen.text((32, y), label, fill=WHITE, font=font(32, True))
            for x, role, color in zip((1008, 1388), ROLES, (WHITE, GREEN), strict=True):
                value = results[role][key]
                display = (
                    clock(value)
                    if key.endswith("_s") and value is not None
                    else "None seen"
                    if value is None
                    else str(value)
                )
                pen.text((x, y), display, fill=color, anchor="ra", font=font(35, True))
        pen.text(
            (32, 648),
            "Times are shown in whole game seconds. The organizer reports its score separately.",
            fill=DIM,
            font=font(23),
        )
        hold(card, 6.0)
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Could not encode the full-game comparison")
    return {"cues": cues, "duration_s": round(length / FPS, 2), "timelapse_speed": 20}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("originals", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--write", action="store_true")
    a = parser.parse_args()
    value = render(a.originals, a.output)
    path = HERE / "film.json"
    if a.write:
        path.write_text(json.dumps(value, indent=2) + "\n")
    else:
        assert value == json.loads(path.read_bytes())
    print(value)
