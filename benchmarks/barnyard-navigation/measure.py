"""Locate the saved arena landmark in a bounded game crop."""

from PIL import ImageChops, ImageStat


def clear_of_cursor(x, y, cursor):
    if cursor is None:
        return True
    cx, cy = cursor
    return x + 56 <= cx - 24 or x >= cx + 24 or y + 36 <= cy - 24 or y >= cy + 24


def reference(im, *, cursor=None, rows=(46, 68, 92)):
    grey = im.convert("L")
    options = []
    for x in (72, 96, 120):
        for y in rows:
            if not clear_of_cursor(x, y, cursor):
                continue
            patch = grey.crop((x, y, x + 56, y + 36))
            options.append((ImageStat.Stat(patch).stddev[0], x, y, patch))
    if not options:
        return None
    texture, x, y, patch = max(options, key=lambda item: item[0])
    return (x, y, patch) if texture >= 10 else None


def position(im, anchor, *, cursor=None):
    if anchor is None:
        return None
    grey = im.convert("L")
    x, y, patch = anchor

    def dist(dx, dy):
        taken = grey.crop((x + dx, y + dy, x + dx + 56, y + dy + 36))
        return ImageStat.Stat(ImageChops.difference(taken, patch)).mean[0]

    candidates = [
        (dist(dx, dy), dx, dy)
        for dx in range(-64, 65, 2)
        for dy in range(-9, 10, 2)
        if clear_of_cursor(x + dx, y + dy, cursor)
    ]
    if not candidates:
        return None
    value, h, v = min(candidates)
    second = min(
        (cost for cost, dx, dy in candidates if abs(dx - h) >= 8), default=value
    )
    if value > 14 or second - value < 1.2 or second < value * 1.12:
        return None
    value, h, v = min(
        (dist(dx, dy), dx, dy)
        for dx in range(h - 1, h + 2)
        for dy in range(v - 1, v + 2)
        if clear_of_cursor(x + dx, y + dy, cursor)
    )
    return x + 28 + h
