"""Extract the printed crash scores from both original camera recordings."""

import argparse
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "successive-obstacles"))
from cards import cards


def extract(folder):
    return {r: cards(folder / ("geometry-" + r)) for r in ("release", "trial")}


def sheet(by_role):
    rows = max(map(len, by_role.values()))
    out = Image.new("RGB", (774, 80 + rows * 96), "#f6f3e9")
    draw = ImageDraw.Draw(out)
    font = ImageFont.truetype(str(HERE.parents[2] / "site/fonts/dm-sans-bold.ttf"), 23)
    for i, (r, crops) in enumerate(by_role.items()):
        x = 24 + i * 380
        draw.text(
            (x, 20),
            "Released driver" if r == "release" else "Cached search grid",
            font=font,
            fill="#182b25",
        )
        for j, (entry, crop) in enumerate(crops):
            y = 65 + j * 96
            draw.text((x, y), f"Frame {entry['frame']}", font=font, fill="#4c6258")
            out.paste(crop.resize((304, 56), Image.Resampling.NEAREST), (x, y + 31))
    return out


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("folder", type=Path)
    args.add_argument("image", type=Path)
    ns = args.parse_args()
    recovered = extract(ns.folder)
    sheet(recovered).save(ns.image)
    print({r: [row for row, _ in c] for r, c in recovered.items()})
