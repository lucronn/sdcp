"""Read the one tile with a different shade in a regularly spaced group."""
from dataclasses import dataclass
from io import BytesIO
import re

import numpy as np
from PIL import Image


def shade_task(controls, goal):
    return ("click" in controls and bool(re.search(r"\b(colou?r|shade)\b", goal))
            and bool(re.search(r"\b(different|differs|distinct)\b", goal))
            and bool(re.search(r"\b(piece|tile|circle|square)s?\b", goal))
            and bool(re.search(r"\b(one|single|odd)\b", goal)))


def axis_centers(values, side):
    groups = []
    for pos in sorted(values):
        if groups and pos - groups[-1][0] <= .13 * side:
            groups[-1].append(pos)
        else:
            groups.append([pos])
    centers = [int(np.median(group)) for group in groups]
    steps = np.diff(centers)
    if len(steps) and (steps.min() < side * .96 or steps.max() > 2.8 * side
                       or steps.max() - steps.min() > max(3, .12 * side)):
        return []
    return centers


def lattices(faces):
    """Every piece must occupy its own cell in a complete, evenly spaced group."""
    tried = set()
    for _, _, side in sorted(faces, key=lambda item: -item[2]):
        group = tuple((x, y) for x, y, size in faces if .90 * side <= size <= 1.11 * side)
        if len(group) < 4 or group in tried:
            continue
        tried.add(group)
        xs = axis_centers((x for x, _ in group), side)
        ys = axis_centers((y for _, y in group), side)
        if not xs or not ys:
            continue
        if len(xs) != len(ys) and (min(len(xs), len(ys)) != 1 or max(len(xs), len(ys)) < 4):
            continue
        indices = {(min(range(len(xs)), key=lambda i: abs(x - xs[i])),
                    min(range(len(ys)), key=lambda j: abs(y - ys[j]))) for x, y in group}
        if len(indices) == len(xs) * len(ys) and len(indices) >= 4:
            yield tuple(xs), tuple(ys), side


@dataclass(frozen=True)
class Board:
    xs: tuple
    ys: tuple
    index: int
    peers: tuple
    odd: tuple
    faint: bool = False

    def matches(self, other):
        if other is None or self.index != other.index:
            return False
        for first, second in ((self.xs, other.xs), (self.ys, other.ys)):
            if len(first) != len(second) or any(abs(a-b) > 3 for a, b in zip(first,second)):
                return False
        return all(abs(a-b) <= 4 for a, b in zip(self.peers + self.odd, other.peers + other.odd))


def uniform_interiors(pixels, xs, ys, colors, offset):
    # Keep the probes in separate JPEG blocks and inside the pictured pieces.
    if offset < 16:
        return False
    height, width = pixels.shape[:2]
    cells = ((x, y) for y in ys for x in xs)
    for (x, y), color in zip(cells, colors):
        for dx, dy in ((0, 0), (-offset, 0), (offset, 0), (0, -offset), (0, offset)):
            cx, cy = x + dx, y + dy
            if cx < 3 or cy < 3 or cx + 3 >= width or cy + 3 >= height:
                return False
            if not np.all(pixels[cy-3:cy+4, cx-3:cx+4] == color):
                return False
    return True


def read_board(image, faces):
    thumb = image.copy()
    thumb.thumbnail((440,440),Image.Resampling.BOX)
    pixels = np.asarray(image)
    sx, sy = image.width / thumb.width, image.height / thumb.height
    candidates = []
    for cols, rows, side in lattices(faces(thumb, 1.8)):
        xs = tuple(round(x*sx) for x in cols)
        ys = tuple(round(y*sy) for y in rows)
        radius = max(1,round(side * sx * .10))
        patches = [pixels[y-radius:y+radius+1, x-radius:x+radius+1] for y in ys for x in xs]
        if any(patch.shape[:2] != (2*radius+1, 2*radius+1) for patch in patches):
            continue
        colors = np.array([np.median(patch, axis=(0,1)) for patch in patches], dtype=int)
        if any(np.mean(np.max(np.abs(patch-color),axis=2)<=4)<.9 for patch,color in zip(patches,colors)):
            continue
        median = np.median(colors, axis=0).astype(int)
        diffs = np.max(np.abs(colors-median),axis=1)
        runner_up, winner = np.argsort(diffs)[-2:]
        faint = bool(diffs[winner] < 4)
        if faint:
            if diffs[winner] < 2 or diffs[runner_up] != 0:
                continue
            if not uniform_interiors(pixels, xs, ys, colors, round(side * sx * .23)):
                continue
        elif diffs[runner_up] > 3 or diffs[winner] < 3 * diffs[runner_up]+2:
            continue
        board = Board(xs, ys, int(winner), tuple(median), tuple(colors[winner]), faint)
        if not any(board.matches(existing) for existing in candidates):
            candidates.append(board)
    return candidates[0] if len(candidates)==1 else None


class OddColor:
    def __init__(self):
        self.seen = None
        self.played = None
        self.pending = None
        self.opened = False
        self.last_menu = None

    def decide(self, obs, square_faces):
        skip = "skip", {}
        if not obs.image:
            return skip
        if self.pending is not None:
            from cave_excavation import applied
            frame, board = self.pending
            self.pending = None
            if applied(obs.last_action or {}, "click", frame, obs.frame):
                if board is None:
                    self.opened = True
                else:
                    self.played = board
            elif (obs.last_action or {}).get("ok") is False:
                self.seen = None
                self.last_menu = None
                return skip
            else:
                # The action could already have run. Require new visible evidence.
                if board is None:
                    self.opened = True
                else:
                    self.played = board
        with Image.open(BytesIO(obs.image)) as source:
            image = source.convert("RGB")
        board = read_board(image, square_faces)
        if board is not None:
            consistent = board.matches(self.seen)
            if consistent and (board.faint or self.seen.faint):
                consistent = board.peers == self.seen.peers and board.odd == self.seen.odd
            self.seen = board
            self.opened = True
            if not consistent or board.matches(self.played):
                return skip
            y, x = divmod(board.index,len(board.xs))
            point = board.xs[x] / image.width, board.ys[y] / image.height
        else:
            self.seen = None
            if self.opened or self.last_menu == obs.image:
                return skip
            self.last_menu = obs.image
            from menu_label import start_button
            point = start_button(image)
            if point is None:
                return skip
        self.pending = obs.frame, board
        return "click", {"x":round(point[0] * obs.info["width"]),
                         "y":round(point[1] * obs.info["height"])}
