"""Locate the nine cell faces and three score cards in an original camera picture."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from statistics import median
import json

from PIL import Image, ImageChops


def mask(image, color, tolerance):
    edges = ImageChops.difference(image, Image.new("RGB", image.size, color)).split()
    error = ImageChops.lighter(ImageChops.lighter(*edges[:2]), edges[2])
    return error.point([255 if level <= tolerance else 0 for level in range(256)])


def runs(values, offset=0):
    start = None
    for i, value in enumerate([*values, False], offset):
        if value and start is None:
            start = i
        elif not value and start is not None:
            yield start, i
            start = None


def locate(picture):
    with Image.open(picture) as file:
        im = file.convert("RGB")
    w, h = im.size
    cards = []
    ys = []
    for color in [(49, 196, 190), (168, 190, 201), (242, 178, 55)]:
        top = 2 * h // 3
        region = im.crop((0, top, w, h))
        bright = mask(region, color, 7)
        # Only a horizontal strip at least 30 pixels wide can be part of the score card.
        strips = [bright.crop((0, y, w, y + 1)).histogram()[-1] > 30 for y in range(region.height)]
        bands = [(a, b) for a, b in runs(strips, top) if 35 < b - a < 120]
        if len(bands) != 1:
            return None
        a, b = bands[0]
        bounds = bright.crop((0, a - top, w, b - top)).getbbox()
        left, right = bounds[0], bounds[2]
        center = (left + right) // 2
        if not 55 <= right - left <= w // 3:
            return None
        cards.append(center)
        # Find the numeral in the lower half, excluding the card border and its label.
        box = (center - 24, (a + b) // 2, center + 25, b - 4)
        glyph = (
            im.crop(box).convert("L").point([255 if x < 85 else 0 for x in range(256)]).getbbox()
        )
        if not glyph or not 8 <= glyph[3] - glyph[1] <= 27:
            return None
        ys.append(box[1] + (glyph[1] + glyph[3]) // 2)
    if cards != sorted(cards) or max(ys) - min(ys) > 2:
        return None
    face = mask(im, (31, 53, 64), 3)
    # Read all three columns. A menu or a partial grid cannot supply nine complete faces.
    rows = []
    for x in cards:
        line = face.crop((x - 16, 0, x - 15, min(ys) - 42))
        spans = [(a, b) for a, b in runs(line.tobytes()) if b - a >= 52]
        if len(spans) != 3:
            return None
        rows.append([(a + b) // 2 for a, b in spans])
    if any(max(points) - min(points) > 3 for points in zip(*rows)):
        return None
    return dict(
        board_x=cards,
        board_y=[round(median(points)) for points in zip(*rows)],
        score_x=cards,
        score_y=round(median(ys)) + 2,
    )


def calibration(root, case):
    for role in ("trial", "release"):
        path = root / (case + "-" + role)
        packets = json.loads((path / "pictures.json").read_bytes())
        seen = set()
        for frame in packets:
            key = frame["image"]
            if key in seen:
                continue
            seen.add(key)
            result = locate(path / "pictures" / (key + ".jpg"))
            if result is not None:
                assert sha256((path / "pictures" / (key + ".jpg")).read_bytes()).hexdigest() == key
                return {
                    **result,
                    "size": [packets[0]["info"]["width"], packets[0]["info"]["height"]],
                    "source": case + "-" + role,
                    "picture": key,
                    "frame": frame["frame"],
                }
    return None


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--study", type=Path, required=True)
    args = parser.parse_args()
    print(
        json.dumps(
            {
                name: calibration(args.root, name)
                for name in json.loads((args.study / "cases.json").read_bytes())["cases"]
            },
            indent=2,
        )
    )
