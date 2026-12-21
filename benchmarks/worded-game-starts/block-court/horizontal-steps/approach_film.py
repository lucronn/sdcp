"""Show the measured landing-column error from original contest JPEGs."""

import argparse
from functools import lru_cache
from io import BytesIO
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

from audit import Episode, HERE, game_folder, read


def film(destination, measured):
    run = Episode(game_folder("known", "preview"), read(HERE/"notebooks.json")["preview"], seconds=60)
    changes = measured["original_approach"]["original_pictures"]
    assert measured["original_approach"]["target_column"] == 3
    fonts = HERE.parents[3]/"site/fonts"
    def font(name, size):
        return ImageFont.truetype(str(fonts/name), size)
    title = font("dm-sans-bold.ttf", 44)
    big = font("dm-sans-bold.ttf", 62)
    body = font("dm-sans.ttf", 25)
    label = font("barlow-semibold.ttf", 23)
    ink, white, dim, gold = "#152330", "#f6f9fc", "#b9cadd", "#ffdd91"
    timeline = [940]*30
    for frame in range(940, 1037):
        repeats = 4 if frame <= 968 else 1
        if frame in (960, 961, 965):
            repeats += 38
        timeline.extend([frame]*repeats)
    timeline.extend([1036]*25)
    command = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", "960x640", "-r", "20", "-i", "-", "-an", "-c:v", "libx264",
               "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
               "-movflags", "+faststart", str(destination)]

    @lru_cache(maxsize=2)
    def scene(f):
        im = Image.new("RGB", (960, 640), ink)
        draw = ImageDraw.Draw(im)
        draw.text((32, 20), "Six presses for five columns", font=title, fill=white)
        draw.text((34, 81), "Tetris practice  /  original game pictures", font=body, fill=dim)
        key = run.by_frame[f]
        with Image.open(BytesIO(run.images[key])) as picture:
            board = picture.crop((497, 67, 797, 667)).convert("RGB").resize((225,450), Image.Resampling.LANCZOS)
        im.paste(board, (72, 144))
        target_x = 72 + round(2.5*22.5)
        draw.polygon([(target_x-7,131),(target_x+7,131),(target_x,140)], fill=gold)
        draw.line([(target_x,597), (target_x,609)], fill=gold, width=2)
        draw.text((target_x,608), "Target 3", font=label, fill=gold, anchor="mt")
        column = next(row["column"] for row in reversed(changes) if row["frame"] <= f)
        draw.text((360,148), f"GAME CLOCK     {f/20:.2f} s", font=label, fill=dim)
        draw.text((360,201), f"Column {column}", font=big, fill=white)
        draw.text((361,289), "Planned landing in column 3", font=body, fill=gold)
        draw.line((362,355,895,355), fill="#35506a", width=2)
        if f < 960:
            message = ["The piece starts in column 8.", "It needs five moves to the left."]
        elif f == 960:
            message = ["Five left presses acknowledged.", "Only four shifts visible.", "The notebook sends a sixth."]
        elif f < 965:
            message = ["The piece reaches column 3.", "The extra press is already in flight."]
        elif f < 973:
            message = ["One column too far.", "The notebook starts steering right."]
        else:
            message = ["The target stays in column 3.", "The piece keeps crossing it."]
        for i, line in enumerate(message):
            draw.text((361,387+43*i), line, font=body, fill=white)
        draw.text((361,566), "Column follows the piece’s left edge.", font=label, fill=dim)
        return im.tobytes()

    with subprocess.Popen(command, stdin=subprocess.PIPE) as enc:
        for f in timeline:
            enc.stdin.write(scene(f))
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError("FFmpeg failed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("result", type=Path, help="approach.json from the original-game audit")
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    film(args.destination, read(args.result))
