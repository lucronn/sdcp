"""Race a conservative footprint against pictured, scrolling obstacles."""

from math import ceil, floor

try:
    import numpy as np
except ModuleNotFoundError:
    np = None

MOVES = ((0, 0), (-6, 0), (6, 0), (0, -6), (0, 6))
KEYS = ([], ["ArrowLeft"], ["ArrowRight"], ["ArrowUp"], ["ArrowDown"])


def accepted(program, frame):
    active = [s["keys"] for s in program if s["start_frame"] <= frame < s["end_frame"]]
    assert len(active) <= 1
    return active[0] if active else []


def translate(x, y, move):
    dx, dy = MOVES[move]
    return min(247, max(8, x + dx)), min(249, max(8, y + dy))


def projected_clearance(mask, speed):
    # Conservative 18-by-18 footprint with an extra row for fractional scroll.
    # Check both adjacent integer rows and the whole pictured footprint.
    if np is None:

        def clear_pixels(x, y, elapsed):
            top, bottom = floor(y - elapsed * speed) - 9, ceil(y - elapsed * speed) + 9
            box = (x - 9, top, x + 9, bottom)
            return (
                min(box[:2]) >= 0
                and box[2] <= mask.width
                and bottom <= mask.height
                and mask.crop(box).getbbox() is None
            )

        return clear_pixels
    ink = np.pad(np.asarray(mask, dtype=bool).astype(np.int32), ((1, 0), (1, 0)))
    summed = ink.cumsum(0).cumsum(1)

    def clear(x, y, elapsed):
        top, bottom = floor(y - elapsed * speed) - 9, ceil(y - elapsed * speed) + 9
        left, right = x - 9, x + 9
        if min(top, left) < 0 or right > mask.width or bottom > mask.height:
            return False
        return not (
            summed[bottom, right]
            - summed[top, right]
            - summed[bottom, left]
            + summed[top, left]
        )

    return clear


HORIZON = 20


def longest(clear, car, prefix, stripe):
    x, y = car[:2]
    cost = moves = 0
    path = b""
    for t, keys in enumerate(prefix, 1):
        direction = KEYS.index(keys)
        x, y = translate(x, y, direction)
        if not clear(x, y, t):
            return {
                "clear_ticks": t - 1,
                "first_blocked_center": [x, y],
                "prefix_blocked": True,
                "path": list(path),
            }
        cost += abs(x - stripe) > 7
        moves += bool(direction)
        path += bytes([direction])
    frontier = {(x, y): (cost, moves, path)}
    elapsed = len(prefix)
    while elapsed < HORIZON:
        following = {}
        for (x, y), (off, pushed, route) in frontier.items():
            for d in range(len(KEYS)):
                nx, ny = translate(x, y, d)
                if not clear(nx, ny, elapsed + 1):
                    continue
                rank = (
                    off + int(abs(nx - stripe) > 7),
                    pushed + int(bool(d)),
                    route + bytes([d]),
                )
                pos = nx, ny
                if pos not in following or rank < following[pos]:
                    following[pos] = rank
        if not following:
            break
        frontier = following
        elapsed += 1
    off, count, route = min(frontier.values())
    return {
        "clear_ticks": elapsed,
        "prefix_blocked": False,
        "path": list(route),
        "off_stripe_ticks": off,
        "input_ticks": count,
    }
