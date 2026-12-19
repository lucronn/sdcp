"""Independently read the two original courts. This module never runs in the participant."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

import numpy as np
from PIL import Image


def longest(line):
    indices = np.flatnonzero(line)
    groups = np.split(indices, np.flatnonzero(np.diff(indices) > 1) + 1)
    group = max(groups, key=len)
    return (int(group[0]), int(group[-1])) if len(group) else None


def locate_cloud(mask, x0, y0, min_x, min_y, maximum, bottom_radius=None):
    ys, xs = np.nonzero(mask)
    if not len(xs):
        return None
    w, h = int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)
    if not min_x <= w <= maximum or not min_y <= h <= maximum:
        return None
    center_y = (int(ys.max()) + int(ys.min())) / 2
    if bottom_radius is not None and ys.max() == mask.shape[0] - 1:
        # The crop ends at the paddle; the top of the 20-pixel ball is still visible.
        center_y = int(ys.min()) + bottom_radius - 0.5
    return [(int(xs.max()) + int(xs.min())) / 2 + x0, center_y + y0]


def read(raw, game):
    with Image.open(BytesIO(raw)) as source:
        assert source.size == (800, 600)
        image = np.asarray(source.convert("RGB"), dtype=np.int16)
    if game == "court_a":
        red, green, blue = image.transpose(2, 0, 1)
        ink = (blue - red > 65) & (green - red > 40)
        guard = longest(ink[315])
        if guard is not None and not 64 <= guard[1] - guard[0] <= 91:
            guard = None
        ball = locate_cloud(
            ink[145:310, 160:640], 160, 145, 14, 8, 23, bottom_radius=10
        )
        bricks = None
        if guard and ink[4:25, 165:260].sum() >= 40:
            # Each brick has a 75 by 20 painted interior on the original board.
            # A passing twenty-pixel ball cannot fill this 48 by 12 sample.
            bricks = sum(
                ink[y - 6 : y + 6, x - 24 : x + 24].mean() > 0.85
                for x in (227, 312, 397, 482, 567)
                for y in (40, 70, 100)
            )
        return dict(
            ball=ball,
            guard=guard,
            bricks=None if bricks is None else int(bricks),
            passed=False,
        )
    if game != "court_b":
        raise ValueError(game)
    ink = image.min(axis=2) > 235
    guard = longest(ink[:, 736])
    if guard is not None and not 67 <= guard[1] - guard[0] <= 89:
        guard = None
    ball = locate_cloud(ink[:, 530:730], 530, 0, 7, 11, 19)
    beyond = locate_cloud(ink[:, 748:795], 748, 0, 7, 11, 19)
    far_beyond = locate_cloud(ink[:, 5:52], 5, 0, 7, 11, 19)
    return dict(
        ball=ball[::-1] if ball else None,
        guard=guard,
        bricks=None,
        passed=beyond is not None,
        far_passed=far_beyond is not None,
    )


def referee(history, pictures, game):
    frames = {}
    for packet in history:
        for t, key in packet["recent"]:
            if t in frames:
                assert frames[t] == key
            frames[t] = key
    cache = {}
    seen = []
    for t, key in sorted(frames.items()):
        if key not in cache:
            raw = pictures(key)
            assert sha256(raw).hexdigest() == key
            cache[key] = read(raw, game)
        seen.append(dict(t=t, key=key, **cache[key]))
    motion = []
    for row in seen:
        if row["ball"] is not None and (
            not motion
            or motion[-1]["ball"] != row["ball"]
            or row["t"] - motion[-1]["t"] > 0.21
        ):
            motion.append(row)
    returns = []
    # Breakout reverses at the bottom of its 320-pixel court. Pong reverses
    # when the ball's leading edge reaches the visible face of the paddle.
    plane = 320 if game == "court_a" else 730
    radius = 10 if game == "court_a" else 7.5
    for i in range(2, len(motion) - 2):
        a, b, c = motion[i - 2 : i + 1]
        last = i
        if motion[i + 1]["ball"][1] == c["ball"][1]:
            # A square ball can slide along the paddle for one rendered frame.
            last += 1
        if last + 2 >= len(motion):
            continue
        d, e = motion[last + 1 : last + 3]
        rows = motion[i - 2 : last + 3]
        if not all(0 < v["t"] - u["t"] <= 0.16 for u, v in zip(rows, rows[1:])):
            continue
        points = [r["ball"] for r in rows]
        if not (
            a["ball"][1] < b["ball"][1] < c["ball"][1] > d["ball"][1] > e["ball"][1]
        ):
            continue
        guard = c["guard"]
        if guard is None or not guard[0] - radius <= points[2][0] <= guard[1] + radius:
            continue
        # The closest sample must reach the paddle face to within one measured frame of travel.
        incoming = points[2][1] - points[1][1]
        if not -3 <= plane - radius - points[2][1] <= incoming + 3:
            continue
        tangent_speed = (b["ball"][0] - a["ball"][0]) / (b["t"] - a["t"])
        expected_tangent = b["ball"][0] + tangent_speed * (d["t"] - b["t"])
        if abs(d["ball"][0] - expected_tangent) > radius:
            continue
        if returns and c["t"] - returns[-1]["time"] < 0.25:
            continue
        returns.append(
            dict(
                time=c["t"],
                guard=list(guard),
                positions=points,
                frames=[[r["t"], r["key"]] for r in rows],
            )
        )

    def passages(field):
        crossings = []
        for a, b in zip(seen, seen[1:]):
            if (
                b.get(field)
                and not a.get(field)
                and (not crossings or b["t"] - crossings[-1]["time"] > 0.35)
            ):
                crossings.append(dict(time=b["t"], picture=b["key"]))
        return crossings

    brick_rows = [r for r in seen if r["bricks"] is not None]
    best = None
    if brick_rows:
        values = {r["bricks"] for r in brick_rows}
        minimum = min(
            v for v in values if sum(r["bricks"] == v for r in brick_rows) >= 3
        )
        first = next(r for r in brick_rows if r["bricks"] == minimum)
        best = dict(
            remaining=minimum,
            removed=15 - minimum,
            time=first["t"],
            picture=first["key"],
        )
    return dict(
        frames=len(seen),
        distinct_pictures=len(cache),
        returns=returns,
        beyond_paddle=passages("passed"),
        beyond_far_paddle=passages("far_passed") if game == "court_b" else None,
        best_bricks=best,
    )


def from_run(run, game):
    root = Path(run)
    return referee(
        json.loads((root / "pictures.json").read_bytes()),
        lambda key: (root / "pictures" / (key + ".jpg")).read_bytes(),
        game,
    )
