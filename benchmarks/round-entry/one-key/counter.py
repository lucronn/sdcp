"""Read the visible counters from GGA JPEGs. This module belongs only to the referee."""
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sources import BUNDLE


def templates(bundle):
    """Calibrate from the static font shipped with the pinned renderer."""
    if sha256(bundle.read_bytes()).hexdigest() != BUNDLE:
        raise ValueError("Unexpected font source")
    font = bundle.read_text().split("const textPatterns = [", 1)[1].split("];", 1)[0]
    patterns = re.findall(r"\x60\n(.*?)\n\x60", font, re.DOTALL)
    if len(patterns) != 94:
        raise ValueError("Incomplete font")
    glyphs = {bytes(36): " "}
    for char in "0123456789-HI":
        lines = patterns[ord(char) - 33].split("\n")
        width = max(map(len, lines))
        left, top = (7 - width) // 2, (7 - len(lines)) // 2
        dots = bytearray(36)
        for y, line in enumerate(lines, top):
            for x, cell in enumerate(line, left):
                if cell == "l":
                    dots[6*y + x] = 1
        glyphs[bytes(dots)] = char
    assert len(glyphs) == 14
    return glyphs


def counters(text):
    """Read complete words only. A fragment cannot supply the leading part of a score."""
    left = re.match(r"(-?(?:0|[1-9][0-9]*)) ", text)
    right = re.search(r"HI (0|[1-9][0-9]*)$", text)
    return (int(left[1]) if left else None, int(right[1]) if right else None)


def reader(bundle):
    glyphs = templates(bundle)
    # The unmodified 100 by 100 canvas fills 95% of the short side.
    # Each font cell has 6 by 6 dots. Sample the middle of each rendered dot.
    columns = np.floor((np.arange(96) + .5) * 3.8).astype(int)
    rows = np.floor((np.arange(6) + .5) * 3.8).astype(int)[:, None]

    @lru_cache(maxsize=32)
    def read(jpeg):
        with Image.open(BytesIO(jpeg)) as image:
            if image.format != "JPEG" or image.size != (640, 400):
                raise ValueError("Expected the original 640 by 400 camera JPEG")
            top = np.asarray(image.crop((130, 10, 510, 34)).convert("L"), dtype=np.int16)
        samples = np.stack([top[rows + dy, columns + dx] for dy, dx in ((0, 0), (0, -1), (-1, 0), (-1, -1))])
        dark = abs(np.median(samples, axis=0) - 97) <= 25
        cells = dark.reshape(6, 16, 6).transpose(1, 0, 2)
        text = "".join(glyphs.get(cell.tobytes(), "?") for cell in cells)
        return counters(text)

    return read


def best(readings):
    """Credit a value only after two consecutive pictures of the same complete number."""
    baseline = [score for score, _ in readings[:4]]
    if not any(left == right == 0 for left, right in zip(baseline, baseline[1:])):
        raise ValueError("Missing initial zero on the current score")
    if any(value not in (None, 0) for pair in readings[:4] for value in pair):
        raise ValueError("Previous points on the opening screen")
    previous = (None, None)
    seen = []
    missing = 0
    for frame, pair in enumerate(readings, 1):
        missing += int(pair[0] is None)
        for label, value, prior in zip(("score", "high"), pair, previous, strict=True):
            if value is not None and value == prior and (not seen or value > seen[-1]["points"]):
                seen.append(dict(frame=frame, points=value, counter=label))
        previous = pair
    if all(score is None for score, _ in readings[4:]):
        raise ValueError("No readable current score after the opening screen")
    peak = max(value for pair in readings for value in pair if value is not None)
    return dict(points=seen[-1]["points"], frame=seen[-1]["frame"], source=seen[-1]["counter"],
                unconfirmed_peak=peak if peak > seen[-1]["points"] else None, unread=missing,
                records=seen)
