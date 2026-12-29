"""Compare the actual revealed-tile readers on matched, freshly typeset JPEGs."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from random import Random
import sys

import numpy as np
from PIL import Image, ImageDraw


FONTS = ("DejaVuSans.ttf", "DejaVuSans-Bold.ttf", "LiberationSans-Regular.ttf")
QUALITIES = (55, 67, 79, 91)
CASES = 120
LABELS = [str(i) for i in range(9)] + ["gap", "clipped", "blank"]


def tiles(seed):
    from numbered_tile_fonts import digit_font

    rng = Random(seed)
    for i in range(CASES):
        name = FONTS[i % len(FONTS)]
        quality = QUALITIES[i % len(QUALITIES)]
        pitch = rng.randrange(34, 47)
        font = digit_font(name, rng.randint(18, round(.61 * pitch)))
        dx, dy = rng.randint(-2, 2), rng.randint(-2, 2)
        light = tuple(rng.randint(188, 245) for _ in range(3))
        dark = tuple(rng.randint(44, 79) for _ in range(3))
        paper, pen = (dark, light) if (i // 12) % 2 else (light, dark)
        separated = (i // 6) % 2 == 0
        for label in LABELS:
            text = label if label.isdigit() else "0"
            x, y, right, bottom = font.getbbox(text)
            w, h = right - x, bottom - y
            left, top = (pitch - w) // 2 + dx, (pitch - h) // 2 + dy
            tile = Image.new("RGB", (pitch, pitch), paper)
            draw = ImageDraw.Draw(tile)
            draw.rectangle((0, 0, pitch - 1, pitch - 1), outline=(4, 4, 4))
            if label != "blank":
                draw.text((left - x, top - y), text, fill=pen, font=font)
            if label == "gap":
                center = top + h // 2
                draw.rectangle((left - 1, center - 1, left + w // 2, center + 1), fill=paper)
            if label == "clipped":
                draw.rectangle((left - 1, top, left + w + 1, top + h // 4), fill=paper)
            out = BytesIO()
            tile.save(out, "JPEG", quality=quality)
            yield i, label, separated, out.getvalue()


def run(modules, seed):
    import agent
    import minefield

    images = sha256()
    outcomes = {label: Counter() for label in LABELS}
    readings = []
    for i, label, separated, data in tiles(seed):
        images.update(sha256(data).digest())
        with Image.open(BytesIO(data)) as picture:
            gray = np.asarray(picture.convert("L"), dtype=np.int16)
            reading = minefield.read_tile(gray, picture, 0, 0, agent.slide_number, separated)
        outcomes[label][str(reading)] += 1
        if label == LABELS[0]:
            assert len(readings) == i
            readings.append([])
        readings[i].append(reading)
    pins = {file: sha256((modules / file).read_bytes()).hexdigest()
            for file in ("minefield.py", "agent.py", "numbered_tile_fonts.py")}
    return dict(seed=seed, modules=pins, images=images.hexdigest(), labels=LABELS,
                counts=outcomes, readings=readings)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("modules", type=lambda p: Path(p).resolve())
    parser.add_argument("seed", type=int)
    args = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    sys.path.insert(0, str(args.modules))
    print(json.dumps(run(args.modules, args.seed)))
