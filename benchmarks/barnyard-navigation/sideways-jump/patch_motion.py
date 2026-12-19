"""Measure the positions of textured scene patches in a bounded game crop."""

from itertools import product

import numpy as np

WIDTH = 19
HEIGHT = 17
XS = (36, 74, 112, 150, 188)
YS = (24, 62, 100, 138, 164, 184, 204)


def grey(image):
    return np.asarray(image.convert("L"), dtype=np.int16)


def locate(base, frame, x, y, cursor=None):
    # Search only full, in-bounds patches. Both input arrays describe the same
    # compositor crop. Positions are relative to its upper-left corner.
    patch = base[y : y + HEIGHT, x : x + WIDTH]
    if float(patch.std()) < 13:
        return None
    low_x, high_x = max(0, x - 38), min(frame.shape[1] - WIDTH, x + 38)
    low_y, high_y = max(0, y - 10), min(frame.shape[0] - HEIGHT, y + 68)
    distance = np.zeros((high_y - low_y + 1, high_x - low_x + 1), dtype=np.int32)
    for j, i in product(range(0, HEIGHT, 3), range(0, WIDTH, 3)):
        distance += np.abs(frame[low_y + j : high_y + j + 1, low_x + i : high_x + i + 1] - patch[j, i])
    if cursor:
        cx, cy = cursor
        if x - 24 <= cx <= x + WIDTH + 24 and y - 24 <= cy <= y + HEIGHT + 24:
            return None
        yy, xx = np.ogrid[low_y : high_y + 1, low_x : high_x + 1]
        distance[
            (xx - 24 <= cx) & (cx <= xx + WIDTH + 24) & (yy - 24 <= cy) & (cy <= yy + HEIGHT + 24)
        ] = 1_000_000
    y0, x0 = np.unravel_index(distance.argmin(), distance.shape)
    cost = int(distance[y0, x0])
    distance[max(0, y0 - 4) : y0 + 5, max(0, x0 - 4) : x0 + 5] = 1_000_000
    # 42 samples choose the location; all 323 pixels independently bound its error.
    if cost > 42 * 14 or int(distance.min()) < 1.25 * cost + 42 * 1.75:
        return None
    xx, yy = int(x0 + low_x), int(y0 + low_y)
    error = float(np.abs(frame[yy : yy + HEIGHT, xx : xx + WIDTH] - patch).mean())
    if error > 14:
        return None
    return [xx - x, yy - y]


def follow(images, cursors):
    arrays = [grey(im) for im in images]
    return {
        f"{x},{y}": [locate(arrays[0], im, x, y, c) for im, c in zip(arrays, cursors, strict=True)]
        for y, x in product(YS, XS)
    }
