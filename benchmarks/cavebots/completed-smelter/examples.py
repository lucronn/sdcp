"""Lay out the actual cameras at five, eight and twelve game frames after each distinct smelter Q."""
from io import BytesIO
import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont
from replay import original

HERE = Path(__file__).resolve().parent


def examples(root, orders, output):
    cards = {}
    for game, results in orders.items():
        directory = root / game
        cameras = json.loads((directory / "pictures.json").read_bytes())
        by_frame = {round(t * 20): key for camera in cameras for t, key in camera["recent"]}
        for order in results:
            if not order["eligible_smelter"]:
                continue
            f = order["frame"]
            frames = [f, f+5, f+8, f+12]
            keys = tuple(by_frame[n] for n in frames)
            if keys in cards:
                continue
            x, y = order["point"]
            pictures = []
            for digest in keys:
                with Image.open(BytesIO(original(directory, digest))) as image:
                    scale = image.width / 960
                    rect = tuple(round(v*scale) for v in (x, y+27, x+176, y+51))
                    pictures.append(image.crop(rect).resize((253, 40), Image.Resampling.LANCZOS))
            cards[keys] = (game, frames, pictures, order["first_camera"])
    font = ImageFont.truetype(str(HERE.parents[2] / "site/fonts/dm-sans.ttf"), 15)
    sheet = Image.new("RGB", (1080, 55 + 88*len(cards)), "#f7f7f4")
    draw = ImageDraw.Draw(sheet)
    for i, label in enumerate(("Q order", "Five frames later", "Eight frames later", "Twelve frames later")):
        draw.text((14+i*265, 16), label, fill="#213637", font=font)
    for row, (game, frames, images, result) in enumerate(cards.values()):
        y = 55 + 88*row
        for col, (frame, image) in enumerate(zip(frames, images, strict=True)):
            x = 14 + 265*col
            draw.text((x, y), f"{game} · {frame/20:.2f} s", fill="#243838", font=font)
            sheet.paste(image, (x, y+23))
    sheet.save(output)


if __name__ == "__main__":
    root, source, output = map(Path, sys.argv[1:])
    examples(root, json.loads(source.read_bytes()), output)
