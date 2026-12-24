"""Show the original Linux scoreboard pictures from both notebooks at 59.8 seconds."""

import argparse
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from live_linux import BENCH, HERE, Episode, read


def render(evidence, destination):
    fonts = BENCH.parent / "site/fonts"
    title = ImageFont.truetype(str(fonts / "dm-sans-bold.ttf"), 33)
    label = ImageFont.truetype(str(fonts / "dm-sans-bold.ttf"), 22)
    text = ImageFont.truetype(str(fonts / "dm-sans.ttf"), 20)
    out = Image.new("RGB", (920, 490), "#13212c")
    pen = ImageDraw.Draw(out)
    pen.text((34, 20), "Tetris on Linux", font=title, fill="#f5f4ef")
    pen.text(
        (34, 76),
        "Same game, seed and 60-second clock within each pair.",
        font=text,
        fill="#bbcad2",
    )
    for n, (role, name) in enumerate(
        (("release", "Released player"), ("revised", "Counts pending shifts"))
    ):
        x = 215 + n * 340
        pen.text((x, 125), name, font=label, fill=("#f1bd76", "#75dbc6")[n])
        for i, b in enumerate(("c", "d")):
            folder = evidence / ("ubuntu-tetris-" + b) / f"{b}-{role}"
            episode = Episode(
                folder, read(HERE.parent / "notebooks.json")[role], seconds=60
            )
            key = episode.by_frame[max(episode.by_frame)]
            with Image.open(BytesIO(episode.images[key])) as frame:
                center = frame.width // 2
                hud = frame.crop((center - 252, 275, center - 29, 385))
                y = 178 + 145 * i
                out.paste(hud, (x, y))
            if n == 0:
                pen.text((35, y + 42), "Board " + b.upper(), font=label, fill="#f5f4ef")
    out.save(destination)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("evidence", type=Path)
    cli.add_argument("png", type=Path)
    args = cli.parse_args()
    render(args.evidence, args.png)
