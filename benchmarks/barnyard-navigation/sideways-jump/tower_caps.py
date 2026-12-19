"""Read the upper-left corners of the two stationary tower caps in the game crop."""

from statistics import median

import numpy as np


def corners(image):
    rgb = np.asarray(image.convert("RGB"), dtype=np.int16)
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    left = (
        (r >= 193)
        & (r <= 225)
        & (g >= 131)
        & (g <= 173)
        & (b >= 98)
        & (b <= 141)
        & (r - g > 39)
        & (g - b > 17)
    )
    right = (r >= 220) & (g >= 183) & (b >= 159) & (r - g >= 10) & (r - g <= 53)

    def corner(mask, x0, x1):
        columns = []
        for y in range(12, 99):
            bits = mask[y, x0:x1]
            starts = np.flatnonzero(np.diff(np.pad(bits.astype(np.int8), 1)) == 1)
            ends = np.flatnonzero(np.diff(np.pad(bits.astype(np.int8), 1)) == -1)
            runs = [(x0 + int(a), int(b - a)) for a, b in zip(starts, ends, strict=True) if b - a >= 19]
            columns.append(runs[0][0] if len(runs) == 1 else None)
        for i in range(len(columns) - 3):
            band = columns[i : i + 4]
            if None not in band and max(band) - min(band) <= 2:
                return [int(median(band)), 12 + i]
        return None

    return [corner(left, 0, 116), corner(right, 128, 248)]
