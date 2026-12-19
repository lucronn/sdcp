"""Follow a moving chain of cells using the supplied rules and game pictures."""

from collections import deque
from dataclasses import dataclass
from io import BytesIO
import re

import numpy as np
from PIL import Image

DIRECTIONS = ((1, 0), (0, 1), (-1, 0), (0, -1))
SKIP = ("skip", {})


def trail_keys(controls, goal):
    rules = (controls + " " + goal).lower()
    if not all(
        re.search(pattern, rules)
        for pattern in (
            r"\b(?:grow|grows|growing|longer|lengthen)\b",
            r"\b(?:food|fruit|apple|pellets?)\b",
            r"\b(?:body|chain|tail|trail|snake|worm)\b",
        )
    ):
        return None
    if not re.search(r"\b(?:turn|steer|move|direction)\b", controls.lower()):
        return None
    if "arrow" in controls.lower():
        keys = ("ArrowRight", "ArrowDown", "ArrowLeft", "ArrowUp")
    elif re.search(r"\bwasd\b", controls.lower()):
        keys = ("d", "s", "a", "w")
    else:
        return None
    wraps = bool(re.search(r"\bwrap(?:s|ping)?\b", rules))
    if re.search(
        r"\b(?:no|not|never|cannot|can't|doesn't)\s+wrap|\bwrapping is disabled", rules
    ):
        wraps = False
    return keys, wraps


def distance(pixels, color):
    return np.max(np.abs(pixels.astype(np.int16) - color), axis=-1)


@dataclass
class Grid:
    xs: np.ndarray
    ys: np.ndarray
    edges: tuple
    border: np.ndarray
    background: np.ndarray
    image_size: tuple

    def valid(self, rgb):
        if rgb.shape[:2] != self.image_size:
            return False
        left, top, right, bottom = self.edges
        cx, cy = (left + right) // 2, (top + bottom) // 2
        return bool(
            np.all(
                distance(rgb[[top, bottom, cy, cy], [cx, cx, left, right]], self.border)
                < 50
            )
        )

    def read(self, rgb):
        centers = rgb[self.ys[:, None], self.xs]
        active = np.argwhere(distance(centers, self.background) > 45)
        paints, groups = [], []
        for y, x in active:
            color = centers[y, x].astype(np.int16)
            index = next(
                (
                    i
                    for i, paint in enumerate(paints)
                    if np.max(np.abs(paint - color)) <= 40
                ),
                None,
            )
            if index is None:
                if len(groups) == 2:
                    return None
                index = len(groups)
                paints.append(color)
                groups.append(set())
            groups[index].add((int(x), int(y)))
        groups.sort(key=len, reverse=True)
        if (
            not groups
            or len(groups[0]) < 2
            or (len(groups) == 2 and len(groups[1]) != 1)
        ):
            return None
        return groups[0], next(iter(groups[1])) if len(groups) == 2 else None


def calibrate(rgb, boxes):
    # Find four long border segments. The cells need not have any named colors.
    height, width = rgb.shape[:2]
    outer = np.median(rgb[[0, 0, -1, -1], [0, -1, 0, -1]], axis=0).astype(np.int16)
    ink = distance(rgb, outer) > 45
    ys = np.flatnonzero(ink.sum(axis=1) >= width * 0.30)
    xs = np.flatnonzero(ink.sum(axis=0) >= height * 0.30)
    if len(xs) < 2 or len(ys) < 2:
        return None
    left, right = int(xs[0]), int(xs[-1])
    top, bottom = int(ys[0]), int(ys[-1])
    if min(right - left, bottom - top) < 40:
        return None
    border = np.median(rgb[top, left:right:3], axis=0).astype(np.int16)
    if any(
        (distance(edge, border) < 40).mean() < 0.85
        for edge in (
            rgb[bottom, left:right],
            rgb[top:bottom, left],
            rgb[top:bottom, right],
        )
    ):
        return None
    field = rgb[top + 1 : bottom, left + 1 : right]
    h, w = field.shape[:2]
    background = np.median(field[::7, ::7].reshape(-1, 3), axis=0).astype(np.int16)
    foreground = distance(field, background) > 45
    # Tiny JPEG edge fragments and long runs of adjoining body cells do not set the scale.
    sides = [
        (r - l + b - t) / 2
        for l, t, r, b in boxes(Image.fromarray(foreground.astype(np.uint8) * 255))
        if 4 <= min(r - l, b - t)
        and max(r - l, b - t) <= min(w, h) / 5
        and 0.75 <= (r - l) / (b - t) <= 1.33
    ]
    if not sides:
        return None
    side = float(np.median(sides))
    fy, fx = np.nonzero(foreground)
    best = None
    for columns in range(
        max(4, int(w / (side * 1.30))), min(128, int(w / (side * 0.83))) + 1
    ):
        pitch = w / columns
        rows = round(h / pitch)
        if not 4 <= rows <= 128 or abs(h / rows - pitch) > 0.12 * pitch:
            continue
        cx = ((np.arange(columns) + 0.5) * pitch).astype(int)
        cy = ((np.arange(rows) + 0.5) * h / rows).astype(int)
        occupied = foreground[cy[:, None], cx]
        coverage = int(occupied[fy * rows // h, fx * columns // w].sum())
        area = int(occupied.sum()) * w * h / (rows * columns)
        overlap = coverage / max(1, len(fx) + area - coverage)
        if best is None or overlap > best[0]:
            best = overlap, cx + left + 1, cy + top + 1
    if best is None or best[0] < 0.7:
        return None
    return Grid(
        best[1],
        best[2],
        (left, top, right, bottom),
        border,
        background,
        (height, width),
    )


def neighbor(cell, direction, size, wrap):
    dx, dy = DIRECTIONS[direction]
    x, y = cell[0] + dx, cell[1] + dy
    w, h = size
    if wrap:
        return x % w, y % h
    return (x, y) if 0 <= x < w and 0 <= y < h else None


def route(head, heading, body, food, size, wrap):
    # Prefer continuing straight when routes are equally short. Occupied cells
    # stay blocked until a subsequent picture shows that the tail has left.
    order = (heading, (heading + 1) % 4, (heading - 1) % 4, (heading + 2) % 4)
    queue = deque([(head, None)])
    seen = set(body)
    while queue:
        cell, first = queue.popleft()
        for direction in order:
            if first is None and direction == (heading + 2) % 4:
                continue
            step = neighbor(cell, direction, size, wrap)
            if step is None or step in seen:
                continue
            initial = direction if first is None else first
            if step == food:
                return initial
            seen.add(step)
            queue.append((step, initial))
    return None


class TrailPlayer:
    def __init__(self, keys, wrap):
        self.keys, self.wrap = keys, wrap
        self.grid = None
        self.stamp = self.moved = -1.0
        self.clear()

    def clear(self):
        self.jpeg = self.body = self.food = self.head = self.heading = None

    def observe(self, rgb, boxes, now):
        if self.grid is None or not self.grid.valid(rgb):
            self.clear()
            self.grid = calibrate(rgb, boxes)
        reading = self.grid.read(rgb) if self.grid else None
        if reading is None:
            self.clear()
            return
        body, self.food = reading
        if self.body is not None and body != self.body:
            entered = body - self.body
            new_head = next(iter(entered)) if len(entered) == 1 else None
            previous = [self.head] if self.head is not None else self.body
            size = len(self.grid.xs), len(self.grid.ys)
            directions = {
                d
                for old in previous
                for d in range(4)
                if neighbor(old, d, size, self.wrap) == new_head
            }
            self.head = new_head
            self.heading = (
                next(iter(directions))
                if new_head is not None and len(directions) == 1
                else None
            )
            self.moved = now
        self.body = body

    def decide(self, obs, boxes):
        frames = obs.frames
        if (
            not frames
            or frames[-1][0] != obs.elapsed_s
            or frames[-1][1] != obs.image
            or any(first[0] >= second[0] for first, second in zip(frames, frames[1:]))
        ):
            self.clear()
            return SKIP
        if obs.elapsed_s == self.stamp:
            return SKIP
        if obs.elapsed_s < self.stamp:
            self.clear()
            self.stamp = -1.0
        fps = obs.info.get("fps", 0)
        if not isinstance(fps, (float, int)) or fps <= 0:
            self.clear()
            return SKIP
        for now, jpeg in frames:
            if now <= self.stamp:
                continue
            if now - self.stamp > 1.5 / fps:
                self.clear()
            self.stamp = now
            if jpeg == self.jpeg:
                continue
            with Image.open(BytesIO(jpeg)) as image:
                self.observe(np.asarray(image.convert("RGB")), boxes, now)
            self.jpeg = jpeg
        if (
            self.head is None
            or self.heading is None
            or self.food is None
            or self.stamp - self.moved > 0.6
        ):
            return SKIP
        size = len(self.grid.xs), len(self.grid.ys)
        direction = route(
            self.head, self.heading, self.body, self.food, size, self.wrap
        )
        if direction is None or direction == self.heading:
            return SKIP
        return "press_key", {"key": self.keys[direction]}
