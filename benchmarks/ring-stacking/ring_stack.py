"""Play a documented three-peg transfer puzzle from the displayed board."""
from dataclasses import dataclass
from io import BytesIO
import re

import numpy as np
from PIL import Image


def ring_task(controls, goal):
    return (bool(re.search(r"\b(?:rings?|dis[ck]s?)\b", goal))
            and "peg" in goal and "rightmost" in goal
            and "larger" in goal and "smaller" in goal
            and all(word in controls for word in ("left", "right", "space", "lift", "drop")))


def next_transfer(positions, target):
    """Find the first legal move on a shortest route from any settled three-peg position."""
    for rank in range(len(positions) - 1, -1, -1):
        origin = positions[rank]
        if origin == target:
            continue
        spare = 3 - origin - target
        if all(peg == spare for peg in positions[:rank]):
            return rank, origin, target
        target = spare
    return None


def runs(bits):
    return np.flatnonzero(np.diff(np.r_[False, bits, False])).reshape(-1, 2)


@dataclass(frozen=True)
class Disk:
    peg: int
    width: int
    top: int
    bottom: int
    lifted: bool


@dataclass(frozen=True)
class Board:
    positions: tuple
    selected: int | None
    lifted: int | None
    plus: tuple | None


def plus_button(image):
    # A plus has two central strokes and ink-free quadrants inside its square button.
    width, height = image.size
    y0 = 4 * height // 5
    ink = np.asarray(image.crop((0, y0, width, height)).convert("L")) > 45
    found = []
    for left, right in runs(ink.any(axis=0)):
        w = right - left
        if not 10 <= w <= min(80, width // 8):
            continue
        column = ink[:, left:right]
        for top, bottom in runs(column.any(axis=1)):
            h = bottom - top
            if not 0.8 * w <= h <= 1.2 * w:
                continue
            glyph = column[top:bottom]
            if (glyph[:max(2,h//4)].sum(axis=1).max() < w*.62
                    or glyph[-max(2,h//4):].sum(axis=1).max() < w*.62
                    or glyph[:, :max(2,w//4)].sum(axis=0).max() < h*.62
                    or glyph[:, -max(2,w//4):].sum(axis=0).max() < h*.62):
                continue
            middle = glyph[h//4: h-h//4, w//4: w-w//4]
            horizontal = middle.sum(axis=1)
            vertical = middle.sum(axis=0)
            if (horizontal.max() >= 0.70 * middle.shape[1]
                    and vertical.max() >= 0.70 * middle.shape[0]
                    and abs(horizontal.argmax() - (middle.shape[0]-1)/2) <= 0.22 * h
                    and abs(vertical.argmax() - (middle.shape[1]-1)/2) <= 0.22 * w
                    and middle.mean() < 0.65):
                found.append((int((left+right)//2), int(y0+(top+bottom)//2)))
    return found[0] if len(found) == 1 else None


def peg_layout(rgb):
    height, width, _ = rgb.shape
    white = rgb.min(axis=2) > 185
    inside = white[height//10:height-height//10]
    lengths = inside.sum(axis=0)
    strips = [(a,b) for a,b in runs(lengths > max(height * 0.12, lengths.max() * 0.48))
              if 2 <= b-a <= width//10]
    if len(strips) != 3:
        return None
    centers = [(a+b)//2 for a,b in strips]
    gaps = np.diff(centers)
    if min(gaps) < width*.09 or min(gaps) < max(gaps)*.88:
        return None
    rows = np.flatnonzero(inside[:,centers].any(axis=1))
    if len(rows) < height*.18:
        return None
    return centers, int(min(gaps)), int(rows[0]+height//10), int(np.median([b-a for a,b in strips]))


def disks_at(rgb, center, gap, peg, top, post_width):
    height = rgb.shape[0]
    radius = int(gap*.47)
    patch = rgb[:, center-radius:center+radius+1]
    saturation = patch.max(axis=2) - patch.min(axis=2)
    material = (saturation > 75) & (patch.max(axis=2) > 130)
    body = material.sum(axis=1)
    candidates = (body >= max(4, post_width*1.35)) & material[:, radius]
    pieces = []
    for y1, y2 in runs(candidates):
        if y2-y1 < 2 or y1 < height*.03 or y2 > height*.94:
            continue
        size = int(np.median(body[y1:y2]))
        if size > gap*.91 or y2-y1 > gap*.39:
            return []
        pieces.append(Disk(peg, size, int(y1), int(y2), bool(y2 <= top+2)))
    return pieces


def outline(image, disk, center, scale):
    """Count reddish edge pixels outside the material's ordinary interior color."""
    half = disk.width/2 + 3
    box = tuple(round(v / scale) for v in (center-half, disk.top-2, center+half, disk.bottom+2))
    area = np.asarray(image.crop(box), dtype=np.int16)
    excess = area[:,:,0] - area[:,:,1]
    h, w = excess.shape
    interior = float(np.median(excess[h//3: max(h//3+1, 2*h//3), w//3:2*w//3]))
    return int((excess > max(23, interior+16)).sum())


def read_board(jpeg, need_plus=False):
    with Image.open(BytesIO(jpeg)) as photo:
        source = photo.convert("RGB")
    scale = min(1.0, 540/max(source.size))
    width, height = (round(size*scale) for size in source.size)
    rgb = np.asarray(source.resize((width, height), Image.Resampling.BILINEAR), dtype=np.int16)
    layout = peg_layout(rgb)
    if layout is None:
        return None
    centers, gap, top, post_width = layout
    disks = []
    hints = []
    for peg, center in enumerate(centers):
        pieces = disks_at(rgb, center, gap, peg, top, post_width)
        resting = [d for d in pieces if not d.lifted]
        if any(a.width >= b.width-1 for a,b in zip(resting,resting[1:])):
            return None
        if resting:
            hints.append((outline(source, resting[0], center, scale), peg))
        disks.extend(pieces)
    disks.sort(key=lambda d:d.width)
    if not 2 <= len(disks) <= 10 or any(b.width-a.width < 2 for a,b in zip(disks, disks[1:])):
        return None
    floating = [i for i,disk in enumerate(disks) if disk.lifted]
    if len(floating) > 1:
        return None
    lifted = floating[0] if floating else None
    hints.sort(reverse=True)
    selected = None
    if lifted is not None:
        selected = disks[lifted].peg
    elif hints and hints[0][0] >= 5 and (len(hints)==1 or hints[0][0] > 2*hints[1][0]+2):
        selected = hints[0][1]
    return Board(tuple(d.peg for d in disks), selected, lifted, plus_button(source) if need_plus else None)


class RingStack:
    def __init__(self, goal):
        self.required = 4 if re.search(r"\b(?:four|4)\s+(?:rings|dis[ck]s)\b",goal) else None
        self.transfer = None
        self.last_photo = None
        self.last_command = None
        self.done = False

    def decide(self, obs):
        skip = ("skip", {})
        if self.done:
            return skip
        if self.last_command:
            frame, tool = self.last_command
            if obs.frame == frame + 4:
                from cave_excavation import applied
                if not applied(obs.last_action or {}, tool, frame, obs.frame):
                    self.last_command = None
                    self.last_photo = None
                    return skip
            if obs.image == self.last_photo and obs.frame-frame < 20:
                return skip
        board = read_board(obs.image, self.required is not None)
        if board is None:
            return skip
        positions, peg = board.positions, board.selected
        if self.required and len(positions) != self.required:
            if (len(positions) + 1 != self.required or board.plus is None or board.lifted is not None
                    or any(p != 0 for p in positions)):
                return skip
            command = "click", {"x":board.plus[0], "y":board.plus[1]}
        elif board.lifted is None:
            move = next_transfer(positions, 2)
            if move is None:
                self.done = True
                return skip
            if peg is None:
                return skip
            rank, origin, dest = move
            if peg == origin:
                self.transfer = (rank, origin, dest, positions)
                key = "Space"
            else:
                key = "ArrowRight" if (origin-peg)%3 == 1 else "ArrowLeft"
            command = "press_key", {"key":key}
        else:
            if self.transfer is None or peg is None:
                return skip
            rank, origin, dest, before = self.transfer
            if (board.lifted != rank or len(positions) != len(before)
                    or any(p != before[i] for i,p in enumerate(positions) if i != rank)):
                return skip
            key = "Space" if peg == dest else ("ArrowRight" if (dest-peg)%3 == 1 else "ArrowLeft")
            command = "press_key", {"key":key}
        self.last_photo = obs.image
        self.last_command = (obs.frame, command[0])
        return command
