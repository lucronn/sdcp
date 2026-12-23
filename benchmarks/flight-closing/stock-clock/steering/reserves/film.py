"""Show the original game, the sampled RGB values, and two measured reserve readings."""

from argparse import ArgumentParser
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont
from read import SLOTS, pictured_reserves

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent))
from balances import photo

FONTS = HERE.parents[4] / "site/fonts"
TITLE = ImageFont.truetype(str(FONTS / "dm-sans-bold.ttf"), 36)
BODY = ImageFont.truetype(str(FONTS / "dm-sans.ttf"), 23)
SMALL = ImageFont.truetype(str(FONTS / "dm-sans.ttf"), 18)
LARGE = ImageFont.truetype(str(FONTS / "dm-sans-bold.ttf"), 52)
BG, TEXT, MUTED, ACCENT = "#14222c", "#f9faf8", "#c0cfd9", "#a2e2bf"


def frame(folder, row):
    from agent import game_frame

    raw = photo(folder / "decision-pictures", row["image_sha256"])
    small, _ = game_frame(raw)
    ships = pictured_reserves(small)
    canvas = Image.new("RGB", (1120, 660), BG)
    draw = ImageDraw.Draw(canvas)
    draw.text((28, 18), "Reading the ship counter", font=TITLE, fill=TEXT)
    draw.text((1090, 34), f'{row["seconds"]:.1f} game seconds', font=SMALL, fill=MUTED, anchor="ra")
    with Image.open(BytesIO(raw)) as source:
        source.thumbnail((650, 367), Image.Resampling.LANCZOS)
        canvas.paste(source, (28, 80))
    draw.text((706, 105), "Reduced picture", font=BODY, fill=MUTED)
    draw.text((704, 148), f"{ships} ships" if ships is not None else "Unreadable", font=LARGE, fill=ACCENT)
    draw.text((706, 260), "Full-size HUD", font=BODY, fill=MUTED)
    original = row.get("ships")
    draw.text((706, 302), f"{original} ships" if original is not None else "Unreadable", font=TITLE, fill=TEXT)
    draw.text((28, 455), "The 51 sampled pixels, enlarged", font=BODY, fill=TEXT)
    pixels = small.load()
    for i, x in enumerate(SLOTS):
        origin = 28 + i * 113
        for j, col in enumerate((x - 1, x, x + 1)):
            for k, y in enumerate((2, 3)):
                corner = (origin + j * 22, 504 + k * 22)
                draw.rectangle((*corner, corner[0] + 20, corner[1] + 20), fill=pixels[col, y])
        draw.text((origin, 558), f"Ship {i + 1}", font=SMALL, fill=MUTED)
    for i, pos in enumerate(((73, 2), (73, 3), (74, 3))):
        x = 958 + i * 22
        draw.rectangle((x, 515, x + 20, 535), fill=pixels[pos])
    draw.text((958, 558), "Dollar sign", font=SMALL, fill=MUTED)
    draw.text((28, 619), "The player already decodes this 200-pixel-wide picture for steering.", font=SMALL, fill=MUTED)
    return canvas


def render(game, output):
    rows = [json.loads(line) for line in (game / "turns.jsonl").read_bytes().splitlines()]
    by_frame = {r["frame"]: r for r in rows}
    report = json.loads((HERE / "stock-holdout.json").read_bytes())
    absent = report["exceptions"]["abstain"][0]["frame"]
    losses = json.loads((HERE.parent.parent / "ship-returns.json").read_bytes())
    first_loss = next(e["first"]["frame"] for e in losses["events"] if e["first"]["seconds"] > 170.2)
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1120x660", "-r", "5",
           "-i", "-", "-an", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as process:
        for pivot in (first_loss, absent):
            for number in range(pivot - 32, pivot + 37, 4):
                output_frame = frame(game, by_frame[number]).tobytes()
                for _ in range(8 if number == pivot else 1):
                    process.stdin.write(output_frame)
        process.stdin.close()
        if process.wait():
            raise RuntimeError("Encoding the reserve counter failed")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("source", "game", "output"):
        cli.add_argument(arg, type=Path)
    args = cli.parse_args()
    sys.path.insert(0, str(args.source.resolve()))
    render(args.game.resolve(), args.output.resolve())
