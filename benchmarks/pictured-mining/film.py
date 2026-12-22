"""Compare the original game cameras and enlarge the first pictured generator purchase."""

import argparse
import json
import subprocess
from bisect import bisect_right
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FONTS = HERE.parents[1] / "site/fonts"
WHITE, DIM, MINT, BG = "#edf4fa", "#b5c4cd", "#afe3bd", "#14212b"
SIZE = (1440, 704)
FPS = 20


@lru_cache
def font(size, bold=False):
    return ImageFont.truetype(
        str(FONTS / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size
    )


def crop(game, box):
    scale = (game.width / 960, game.height / 540) * 2
    return game.crop(
        tuple(round(v * ratio) for v, ratio in zip(box, scale, strict=True))
    )


def render(root, output):
    result = json.loads((HERE / "results.json").read_bytes())

    @lru_cache(maxsize=12)
    def original(key):
        with Image.open(root / "pictures" / (key + ".jpg")) as im:
            return im.convert("RGB")

    def roll(name):
        return {
            round(t * 20): key
            for row in json.loads((root / name / "pictures.json").read_bytes())
            for t, key in row["recent"]
        }

    cmd = [
        "ffmpeg",
        "-y",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1440x704",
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
        str(output),
    ]
    cues = {}
    length = 0
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
        for case, prefix, label in (
            ("Mac A", "A", "Mac  /  first wording"),
            ("Linux B", "linux-B", "Linux  /  second wording"),
        ):
            cues[case] = length / FPS
            cameras = {role: roll(prefix + "-" + role) for role in ("release", "trial")}
            assert all(len(cam) == 596 for cam in cameras.values())
            base = Image.new("RGB", SIZE, BG)
            draw = ImageDraw.Draw(base)
            draw.text(
                (28, 19),
                "Can it still mine when the instructions change?",
                fill=WHITE,
                font=font(43, True),
            )
            draw.text((30, 91), label + "  /  2× game speed", fill=DIM, font=font(23))
            for x, title, color in (
                (28, "Previous notebook", WHITE),
                (737, "Revised notebook", MINT),
            ):
                draw.text((x, 152), title, fill=color, font=font(31, True))
            for tick in range(2, 597, 2):
                frame = base.copy()
                pen = ImageDraw.Draw(frame)
                for x, role in ((28, "release"), (737, "trial")):
                    score = result[case][role]
                    game = original(cameras[role][tick])
                    frame.paste(
                        game.resize((675, 380), Image.Resampling.LANCZOS), (x, 207)
                    )
                    count = bisect_right(score["dig_frames"], tick)
                    paid = sum(
                        item["recipe"] == "power" and item["observed_frame"] <= tick
                        for item in score["purchases"]
                    )
                    pen.text(
                        (x, 608),
                        f"Blocks excavated  {count}     /     Generators bought  {paid}",
                        fill=WHITE,
                        font=font(24, True),
                    )
                pen.text(
                    (1410, 93),
                    f"{tick / 20:.1f} game seconds",
                    fill=DIM,
                    font=font(23),
                    anchor="ra",
                )
                encoder.stdin.write(frame.tobytes())
                length += 1
            if case == "Mac A" and result[case]["trial"]["generators"]:
                cues["purchase"] = length / FPS
                first = next(
                    v
                    for v in result[case]["trial"]["purchases"]
                    if v["recipe"] == "power"
                )
                card = Image.new("RGB", SIZE, BG)
                pen = ImageDraw.Draw(card)
                pen.text(
                    (30, 24),
                    "What counted as a purchase?",
                    fill=WHITE,
                    font=font(45, True),
                )
                pen.text(
                    (32, 102),
                    "The game offered a generator for one iron and six stone. The notebook pressed Q.",
                    fill=DIM,
                    font=font(26),
                )
                for x, tick, label in (
                    (30, first["frame"], "The offer"),
                    (738, first["observed_frame"], "After the game accepted Q"),
                ):
                    game = original(cameras["trial"][tick])
                    cx, cy = first["point"]

                    tooltip = crop(game, (cx - 6, cy + 22, cx + 325, cy + 99)).resize(
                        (652, 152), Image.Resampling.LANCZOS
                    )
                    counter = crop(game, (644, 490, 804, 534)).resize(
                        (438, 120), Image.Resampling.LANCZOS
                    )
                    pen.text((x, 202), label, fill=MINT, font=font(31, True))
                    card.paste(tooltip, (x, 268))
                    card.paste(counter, (x, 461))
                    pen.text(
                        (x, 625),
                        f"Game camera at {tick / 20:.1f} seconds",
                        fill=DIM,
                        font=font(24),
                    )
                raw = card.tobytes()
                for _ in range(5 * FPS):
                    encoder.stdin.write(raw)
                    length += 1
        cues["results"] = length / FPS
        card = Image.new("RGB", SIZE, BG)
        pen = ImageDraw.Draw(card)
        pen.text(
            (28, 25),
            "Generators paid for in 30 seconds",
            fill=WHITE,
            font=font(48, True),
        )
        for x, label in ((940, "Previous"), (1375, "Revised")):
            pen.text((x, 166), label, fill=DIM, font=font(28), anchor="ra")
        for i, (name, label) in enumerate(
            (
                ("Mac A", "Mac  /  first wording"),
                ("Mac B", "Mac  /  second wording"),
                ("Linux B", "Linux  /  second wording"),
            )
        ):
            y = 236 + i * 97
            pen.text((35, y), label, fill=WHITE, font=font(34, True))
            for x, role, color in ((940, "release", WHITE), (1375, "trial", MINT)):
                pen.text(
                    (x, y),
                    str(result[name][role]["generators"]),
                    fill=color,
                    font=font(40, True),
                    anchor="ra",
                )
        pen.text(
            (35, 594),
            "Each purchase needed a pictured offer, an accepted input and the matching stone debit.",
            fill=DIM,
            font=font(25),
        )
        raw = card.tobytes()
        for _ in range(5 * FPS):
            encoder.stdin.write(raw)
            length += 1
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("FFmpeg could not encode the mining replay")
    return {"cues": cues, "duration_s": round(length / FPS, 2)}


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
        assert json.loads(path.read_bytes()) == value
    print(value)
