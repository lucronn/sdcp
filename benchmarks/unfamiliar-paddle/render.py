"""Render the original court pictures on a common game clock."""

from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont, ImageOps

from check_external import contents

HERE = Path(__file__).resolve().parent
BG, FG, MUTED = "#172027", "#f2f3eb", "#b9cbc6"


def load_run(role, axis):
    files = contents(HERE / "games" / (role + "-" + axis + ".tar.xz"))
    ticks = {
        round(t * 20): k
        for r in json.loads(files["pictures.json"])
        for t, k in r["recent"]
    }
    return {tick: files["pictures/" + key + ".jpg"] for tick, key in ticks.items()}


def fitted(canvas, photo, box):
    x, y, w, h = box
    scaled = ImageOps.contain(photo, (w, h), Image.Resampling.NEAREST)
    canvas.paste(scaled, (x + (w - scaled.width) // 2, y + (h - scaled.height) // 2))


def render(role):
    report = json.loads((HERE / "external.json").read_bytes())
    title = ImageFont.load_default(size=28)
    label = ImageFont.load_default(size=20)
    small = ImageFont.load_default(size=16)
    sheet = Image.new("RGB", (1040, 620), BG)
    pen = ImageDraw.Draw(sheet)
    pen.text((20, 14), "Two players, the same incoming ball", font=title, fill=FG)
    for i, name in enumerate(("Approach", "At the paddle", "After contact")):
        pen.text((265 + i * 255, 62), name, font=label, fill=MUTED)
    command = [
        "ffmpeg",
        "-v",
        "error",
        "-nostdin",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "992x574",
        "-r",
        "20",
        "-i",
        "pipe:0",
        "-an",
        "-c:v",
        "libx264",
        "-threads",
        "2",
        "-preset",
        "fast",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(HERE / "replay.mp4"),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as ff:
        for game_i, (axis, game) in enumerate((("a", "breakout"), ("b", "pong"))):
            (contact,) = report[game][role]["returns"]
            hit = round(contact["time"] * 20)
            pair = [load_run(s, axis) for s in ("baseline", role)]
            view = (160, 0, 640, 320) if axis == "a" else (0, 0, 800, 600)
            detail = (377, 264, 567, 320) if axis == "a" else (662, 30, 799, 122)
            for j, pictures in enumerate(pair):
                sy = 94 + (game_i * 2 + j) * 129
                pen.text((20, sy + 20), game.title(), font=label, fill=FG)
                pen.text(
                    (20, sy + 55),
                    "Installed" if j == 0 else "Paddle controller",
                    font=small,
                    fill=MUTED,
                )
                for i, tick in enumerate((hit - 2, hit, hit + 4)):
                    with Image.open(BytesIO(pictures[tick])) as im:
                        fitted(sheet, im.crop(detail), (238 + i * 255, sy, 244, 100))
                    pen.text(
                        (318 + i * 255, sy + 101),
                        f"{tick / 20:.2f} s",
                        font=small,
                        fill=MUTED,
                    )
            for tick in range(hit - 44, hit + 34):
                canvas = Image.new("RGB", (992, 574), BG)
                draw = ImageDraw.Draw(canvas)
                draw.text((18, 13), game.title(), font=title, fill=FG)
                draw.text(
                    (785, 23), f"Game clock  {tick / 20:.2f} s", font=small, fill=MUTED
                )
                for j, pictures in enumerate(pair):
                    x = 14 + j * 486
                    draw.text(
                        (x, 63),
                        "Installed player" if j == 0 else "SDCP paddle controller",
                        font=label,
                        fill=FG,
                    )
                    with Image.open(BytesIO(pictures[tick])) as im:
                        fitted(canvas, im.crop(view), (x, 98, 475, 300))
                        fitted(canvas, im.crop(detail), (x, 414, 475, 140))
                ff.stdin.write(canvas.tobytes())
        ff.stdin.close()
        if ff.wait():
            raise RuntimeError("FFmpeg failed")
    sheet.save(HERE / "contacts.png")


if __name__ == "__main__":
    render(sys.argv[1] if len(sys.argv) > 1 else "short")
