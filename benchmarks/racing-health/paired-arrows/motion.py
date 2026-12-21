"""Locate the racing square independently in the original organizer pictures."""

from functools import lru_cache
from hashlib import sha256
from pathlib import Path

import numpy as np
from PIL import Image


def field_bounds(path):
    with Image.open(path) as source:
        a = np.asarray(source.convert("RGB"), dtype=np.int16)
    background = np.max(abs(a - (254, 222, 173)), axis=2) <= 14
    y, x = np.nonzero(background)
    bounds = int(x.min()), int(y.min()), int(x.max() + 1), int(y.max() + 1)
    assert bounds[2] - bounds[0] == bounds[3] - bounds[1] >= 256
    return bounds


def center(image):
    r, g, b = np.asarray(image, dtype=np.int16).transpose(2, 0, 1)
    blue = (b > 150) & (b > g + 54) & (b > r + 50)
    if np.count_nonzero(blue[7:50, 24:232]) > 500:
        return "menu", None
    ink = blue | ((r < 50) & (g < 50) & (b < 60))
    top = 55
    area = np.pad(ink[top:].astype(np.int32), ((1, 0), (1, 0)))
    sums = area.cumsum(axis=0, dtype=np.int32).cumsum(axis=1, dtype=np.int32)
    size = 16
    counts = (
        sums[size:, size:]
        - sums[:-size, size:]
        - sums[size:, :-size]
        + sums[:-size, :-size]
    )
    peak = int(counts.max())
    if peak < 165:
        return "racing", None
    y, x = np.nonzero(counts >= peak - 2)
    if int(x.max() - x.min()) > 5 or int(y.max() - y.min()) > 5:
        return "racing", None
    return "racing", (
        float(np.median(x)) + size / 2,
        top + float(np.median(y)) + size / 2,
    )


class Pictures:
    def __init__(self, root, packets):
        self.root = Path(root) / "pictures"
        self.frames = {
            round(t * 20): key for row in packets for t, key in row["recent"]
        }
        self.bounds = field_bounds(self.root / (self.frames[1] + ".jpg"))
        self.locate = lru_cache(maxsize=2048)(self._locate)

    def _locate(self, key):
        path = self.root / (key + ".jpg")
        assert sha256(path.read_bytes()).hexdigest() == key
        with Image.open(path) as source:
            normalized = (
                source.convert("RGB")
                .crop(self.bounds)
                .resize((256, 256), Image.Resampling.BOX)
            )
        return center(normalized)

    def at(self, frame):
        return self.locate(self.frames[frame])
