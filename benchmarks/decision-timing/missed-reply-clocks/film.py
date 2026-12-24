"""Show the actual camera and the two measured routes to a half-second reply."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont, ImageOps
from verify import inspect

HERE = Path(__file__).resolve().parent
FONTS = HERE.parents[2] / "site/fonts"
NAVY, WHITE, GRAY, GREEN, ORANGE = "#15242b", "#f1f5ef", "#b2c4c6", "#98dfbd", "#fac193"


def render(root, target):
    fonts = {}

    def text(draw, x, y, value, size=24, color=WHITE, bold=False):
        key = size, bold
        if key not in fonts:
            fonts[key] = ImageFont.truetype(str(FONTS / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size)
        draw.text((x, y), value, font=fonts[key], fill=color, anchor="lt")

    photos = []
    measured = []
    for name in ("pause-first", "pause-reversed"):
        folder = root / name
        row, = [r for r in (json.loads(l) for l in (folder / "turns.jsonl").read_bytes().splitlines())
                if r["frame"] == 332]
        picture = folder / "pictures" / (row["image_sha256"] + ".jpg")
        assert sha256(picture.read_bytes()).hexdigest() == row["image_sha256"]
        photos.append(picture)
        gap, = [g for g in inspect(folder)["gaps"] if g["issued"] == 332]
        measured.append(gap)
    assert photos[0].name == photos[1].name
    judge = json.loads((HERE.parents[1] / "four-in-a-row/judge-cameras.json").read_bytes())["transfer"]
    xs, ys = judge["x"], judge["y"]
    with Image.open(photos[0]) as original:
        box = (min(xs)-60, min(ys)-65, max(xs)+60, max(ys)+60)
        board = ImageOps.contain(original.convert("RGB").crop(box), (490, 360), Image.Resampling.LANCZOS)
    target.parent.mkdir(exist_ok=True, parents=True)
    ffmpeg = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1280x720",
              "-r", "20", "-i", "-", "-an", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p",
              "-movflags", "+faststart", str(target)]
    with subprocess.Popen(ffmpeg, stdin=subprocess.PIPE) as process:
        for frame in range(240):
            moment = frame / 20
            image = Image.new("RGB", (1280, 720), NAVY)
            draw = ImageDraw.Draw(image)
            text(draw, 42, 37, "Where did the half-second go?", 50, bold=True)
            text(draw, 44, 108, "Same notebook. Same picture. A 450 ms test delay in two different places.", 26, GRAY)
            text(draw, 48, 196, "Original game camera", 28, bold=True)
            image.paste(board, (48 + (490-board.width)//2, 252 + (360-board.height)//2))
            text(draw, 48, 633, "Frame 332 in both runs", 23, GRAY)
            for i, row in enumerate(measured):
                y = 195 + 218*i
                text(draw, 601, y, "First run" if i == 0 else "Second run", 29, bold=True)
                reveal = min(1.0, max(0.0, (moment - 3*i) / 1.8))
                for n, (label, key, color) in enumerate((("Prepare request", "preparation", ORANGE),
                                                         ("Player decides", "player", GREEN))):
                    dy = y + 55 + n*55
                    text(draw, 601, dy, label, 23)
                    draw.rounded_rectangle((798, dy, 1093, dy+23), radius=3, fill="#32434a")
                    ms = row["stage_ms"][key]
                    width = round(295 * min(ms/500, 1) * reveal)
                    if width:
                        draw.rectangle((798, dy, 798+width-1, dy+23), fill=color)
                    if reveal == 1:
                        text(draw, 1110, dy, f"{ms:.1f} ms", 23, color, True)
                if reveal == 1:
                    text(draw, 601, y+162, f'{row["round_trip_ms"]:.0f} ms round trip · {len(row["missing"])} updates missed',
                         22, GRAY)
            if moment >= 6:
                text(draw, 601, 637, "Ordinary practice retained one 88-byte clock.", 23, GREEN)
            process.stdin.write(image.tobytes())
        process.stdin.close()
        if process.wait():
            raise RuntimeError("Replay encoding failed")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("games", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    render(args.games, args.output)
