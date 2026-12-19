"""Place a pictured falling piece on the visible pile using the supplied controls."""

from collections import Counter
from io import BytesIO
import re

import numpy as np
from PIL import Image

from growing_trail import SKIP, calibrate, distance


def block_keys(controls, goal):
    controls, goal = controls.lower(), goal.lower()
    if not (
        re.search(r"\b(?:rows?|lines?)\b", goal)
        and re.search(r"\b(?:complete|clear|fill)\w*\b", goal)
        and re.search(r"\b(?:falling|fall|drop)\w*\b", controls + " " + goal)
        and re.search(r"\brotat\w*\b", controls)
    ):
        return None
    if not all(word in controls for word in ("arrow", "left", "right", "up", "down")):
        return None
    clauses = re.split(r"[.,;]|\band\s+(?=(?:the\s+)?(?:up|down)\b)", controls)
    turns = [c for c in clauses if "rotat" in c]
    falls = [c for c in clauses if re.search(r"faster|speed|drops?|descend", c)]
    if not turns or not falls:
        return None
    if any(re.search(r"\bup\b[^.,;]*?rotat", c) for c in turns) and any(
        re.search(r"\bdown\b", c) for c in falls
    ):
        return "ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"
    return None


def cell_boxes(mask):
    """Pair a horizontal run with the vertical run crossing its midpoint."""
    ink = np.asarray(mask, dtype=bool)
    boxes = set()
    columns = {}
    for y in np.flatnonzero(ink.any(axis=1)):
        ends = np.flatnonzero(np.diff(np.pad(ink[y], 1)))
        for left, right in ends.reshape(-1, 2):
            if right - left < 4:
                continue
            x = (left + right) // 2
            if x not in columns:
                columns[x] = np.flatnonzero(np.diff(np.pad(ink[:, x], 1)))
            spans = columns[x]
            idx = np.searchsorted(spans, y, side="right")
            top, bottom = spans[idx - 1 : idx + 1]
            if 0.75 <= (right - left) / (bottom - top) <= 1.33:
                boxes.add((left, top, right, bottom))
    return boxes


def normalize(cells):
    x0 = min(x for x, _ in cells)
    y0 = min(y for _, y in cells)
    return tuple(sorted((x - x0, y - y0) for x, y in cells))


def connected(cells):
    if not cells:
        return False
    seen = {next(iter(cells))}
    while True:
        neighbors = {
            (x + dx, y + dy)
            for x, y in seen
            for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0))
        }
        more = neighbors & cells - seen
        if not more:
            return len(seen) == len(cells)
        seen.update(more)


def landed(pile, shape, left, top, height):
    cells = {(x + left, y + top) for x, y in shape}
    if any(y >= height for _, y in cells) or cells & pile:
        return None
    while all(y + 1 < height and (x, y + 1) not in pile for x, y in cells):
        cells = {(x, y + 1) for x, y in cells}
    return cells


def evaluate(cells, width, height):
    full = sorted(y for y, n in Counter(y for _, y in cells).items() if n == width)
    heights = [0] * width
    occupied = 0
    for x, y in cells:
        if y in full:
            continue
        depth = height - y - sum(line > y for line in full)
        heights[x] = max(heights[x], depth)
        occupied += 1
    holes = sum(heights) - occupied
    roughness = sum(abs(a - b) for a, b in zip(heights, heights[1:]))
    return (
        9 * len(full)
        - 7 * holes
        - 0.65 * sum(heights)
        - 0.45 * roughness
        - 0.8 * max(heights)
    )


def placement(piece, pile, width, height):
    shape = normalize(piece)
    x0, y0 = min(x for x, _ in piece), min(y for _, y in piece)
    seen = set()
    best = None
    for turns in range(4):
        if shape in seen:
            break
        seen.add(shape)
        for x in range(width - max(dx for dx, _ in shape)):
            # Leave space to move sideways in this orientation before dropping.
            if any(
                (col + dx, y0 + dy) in pile
                for col in range(min(x, x0), max(x, x0) + 1)
                for dx, dy in shape
            ):
                continue
            final = landed(pile, shape, x, y0, height)
            if final is None:
                continue
            rank = (evaluate(pile | final, width, height), -turns, -abs(x - x0), -x)
            if best is None or rank > best[0]:
                best = rank, turns, x
        shape = normalize([(-y, x) for x, y in shape])
    return best[1:] if best else None


class BlockPlayer:
    def __init__(self, keys):
        self.left, self.right, self.rotate, self.down = keys
        self.grid = None
        self.pile = None
        self.jpeg = None
        self.previous_cells = None
        self.stamp = -1

    def decide(self, obs):
        if obs.elapsed_s < self.stamp:
            self.grid = self.pile = self.jpeg = self.previous_cells = None
        self.stamp = obs.elapsed_s
        if not obs.image:
            return SKIP
        if obs.image == self.jpeg and not (obs.last_action or {}).get("error"):
            return SKIP
        self.jpeg = obs.image
        with Image.open(BytesIO(obs.image)) as im:
            rgb = np.asarray(im.convert("RGB"))
        if self.grid is None or not self.grid.valid(rgb):
            self.pile = self.previous_cells = None
            self.grid = calibrate(rgb, cell_boxes)
        if self.grid is None:
            return SKIP
        g = self.grid
        centers = rgb[g.ys[:, None], g.xs]
        cells = {
            (int(x), int(y))
            for y, x in np.argwhere(distance(centers, g.background) > 45)
        }
        previous = self.previous_cells
        self.previous_cells = cells
        if (
            self.pile is None
            and previous
            and previous != cells
            and len(previous) <= 4
            and len(cells) == 4
            and connected(cells)
            and max(y for _, y in cells) < len(g.ys) - 1
        ):
            # A lone four-cell shape has moved with empty space beneath it.
            self.pile = set()
        # A piece entering at the top can identify the pile left by the prior
        # placement, even after a full line vanished with that placement.
        upper = {(x, y) for x, y in cells if y < 4}
        lower = cells - upper
        if (
            upper
            and len(upper) <= 4
            and min(y for _, y in upper) == 0
            and connected(upper)
            and all(y > max(v for _, v in upper) + 1 for _, y in lower)
        ):
            self.pile = lower
        if self.pile is None or not self.pile <= cells:
            return SKIP
        piece = cells - self.pile
        if len(piece) != 4 or not connected(piece):
            return SKIP
        paint = np.array([centers[y, x] for x, y in piece], dtype=np.int16)
        if np.ptp(paint, axis=0).max() > 50:
            return SKIP
        plan = placement(piece, self.pile, len(g.xs), len(g.ys))
        if not plan:
            return SKIP
        turns, target = plan
        x = min(col for col, _ in piece)
        key = (
            self.rotate
            if turns
            else self.left
            if target < x
            else self.right
            if target > x
            else self.down
        )
        return "press_key", {"key": key}
