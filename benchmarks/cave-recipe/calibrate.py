"""Rebuild the Q, W, word and price stencils from the single calibration picture."""

import json
from pathlib import Path
from PIL import Image, ImageChops

from generator import GENERATOR_FIELDS, GENERATOR_INK, Q_KEY, W_KEY

HERE = Path(__file__).resolve().parent


def mask(board, y):
    line = board.crop((41, y, 311, y + 15)).convert("L")
    edges = Image.blend(line.crop((0, 0, 270, 1)), line.crop((0, 14, 270, 15)), 0.5)
    return (
        ImageChops.subtract(line, edges.resize(line.size, Image.Resampling.NEAREST))
        .point(GENERATOR_INK)
        .convert("1")
    )


def bits(line, x, width):
    return int.from_bytes(line.crop((x, 1, x + width, 13)).tobytes(), "big")


if __name__ == "__main__":
    [ref] = [
        row
        for row in json.loads((HERE / "labels.json").read_bytes())
        if row["use"] == "calibration"
    ]
    with Image.open(HERE / "crops" / (ref["source"] + ".png")) as img:
        q = mask(img, 38)
        w = mask(img, 60)
    assert bits(q, 11, 8) == Q_KEY and bits(w, 11, 8) == W_KEY
    for x, width, _limit, reference in GENERATOR_FIELDS:
        assert bits(q, x, width) == reference
    print(ref["source"])
