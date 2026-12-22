"""Draw each contestant's detected cell centers over the same original opening."""

from argparse import ArgumentParser
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from film import font
from geometry import load_reader
from referee import opening_bounds


def draw(opening, release, trial, output):
    original = Image.open(opening).convert("RGB")
    pixels = np.asarray(original, dtype=np.int16)
    xs, ys = opening_bounds(pixels)
    gray = np.asarray(original.convert("L"), dtype=np.int16)
    margin = 8
    box = (
        max(0, xs[0] - margin),
        max(0, ys[0] - margin),
        min(original.width, xs[-1] + margin),
        min(original.height, ys[-1] + margin),
    )
    result = Image.new("RGB", (912, 563), "#111a23")
    layout = ImageDraw.Draw(result)
    layout.text(
        (20, 14), "One opening picture, two board readings", font=font(30), fill="white"
    )
    for i, (label, path, color) in enumerate(
        (("Released player", release, "#ffd39c"), ("Candidate", trial, "#90e8b1"))
    ):
        grid = load_reader(path, "grid_picture_" + str(i)).opening_grid(gray)
        assert grid is not None
        left = 20 + i * 450
        layout.text(
            (left, 70),
            f"{label}   {len(grid.xs) - 1} × {len(grid.ys) - 1}",
            font=font(22),
            fill=color,
        )
        shot = original.crop(box).resize((422, 422), Image.Resampling.LANCZOS)
        pen = ImageDraw.Draw(shot)
        for row in range(len(grid.ys) - 1):
            for col in range(len(grid.xs) - 1):
                pt = grid.center(row, col)
                x = (pt["x"] - box[0]) * 422 / (box[2] - box[0])
                y = (pt["y"] - box[1]) * 422 / (box[3] - box[1])
                pen.ellipse(
                    (x - 3, y - 3, x + 3, y + 3), fill=color, outline="#16212c", width=1
                )
        result.paste(shot, (left, 110))
    layout.text(
        (22, 538),
        "Each dot is one square center reported by the reader.",
        font=font(16),
        fill="#cbd2d8",
    )
    result.save(output)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("opening", "release", "trial", "output"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    draw(args.opening, args.release, args.trial, args.output)
