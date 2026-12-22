"""Read a covered minefield from its bevels and play from the visible clues."""

from dataclasses import dataclass
from io import BytesIO
import re

from PIL import Image

try:
    import numpy as np
except ModuleNotFoundError as exc:
    if exc.name != "numpy":
        raise
    np = None


def minefield_rules(controls, goal):
    controls, goal = controls.lower(), goal.lower()
    return bool(re.search(r"\b(?:click|tap)\b", controls)
                and "reveal" in controls and re.search(r"\bmines?\b", goal)
                and "number" in goal and re.search(r"\b(?:neighbou?r\w*|adjacent)\b", goal))


def fences(gray, axis):
    counts = (np.diff(gray, axis=axis) >= 24).sum(axis=1-axis)
    active = np.flatnonzero(counts >= max(16, counts.max() * .55))
    peaks = []
    for run in np.split(active, np.flatnonzero(np.diff(active) > 1) + 1):
        if run.size:
            peaks.append(int(run[counts[run].argmax()]) + 1)
    best = ()
    for i, x in enumerate(peaks[:-1]):
        for y in peaks[i+1:]:
            pitch = y-x
            if pitch < 12:
                continue
            if pitch > 100:
                break
            run = [x, y]
            for z in peaks:
                expected = x + len(run)*pitch
                if z > expected+2:
                    break
                if abs(z-expected) <= 2:
                    run.append(z)
            if len(run) > len(best):
                best = tuple(run)
    return best if len(best) >= 5 else ()


@dataclass(frozen=True)
class Grid:
    xs: tuple
    ys: tuple

    def center(self, row, col):
        return {"x": (self.xs[col]+self.xs[col+1])//2,
                "y": (self.ys[row]+self.ys[row+1])//2}

    def tiles(self, gray):
        for top, bottom in zip(self.ys, self.ys[1:]):
            for left, right in zip(self.xs, self.xs[1:]):
                yield gray[top:bottom, left:right]

    @property
    def width(self):
        return len(self.xs) - 1


def raised(tile):
    h, w = tile.shape
    inset_y, inset_x = max(1, h//24), max(1, w//24)
    middle_y, middle_x = slice(h//4, 3*h//4), slice(w//4, 3*w//4)
    return (np.median(tile[inset_y, middle_x]) - np.median(tile[-inset_y-1, middle_x]) > 22
            and np.median(tile[middle_y, inset_x]) - np.median(tile[middle_y, -inset_x-1]) > 22)


def opening_grid(gray):
    xs, ys = fences(gray, 1), fences(gray, 0)
    if not xs or not ys or abs(np.median(np.diff(xs))-np.median(np.diff(ys))) > 2:
        return None
    grid = Grid(xs, ys)
    if all(raised(tile) for tile in grid.tiles(gray)):
        return grid
    return None


COVERED = -1
UNREAD = -2


def read_cells(grid, picture, gray, read_number):
    board = []
    for index, tile in enumerate(grid.tiles(gray)):
        if raised(tile):
            board.append(COVERED)
            continue
        h, w = tile.shape
        cy, cx = slice(h//4, 3*h//4), slice(w//4, 3*w//4)
        borders = (tile[0, cx], tile[-1, cx], tile[cy, 0], tile[cy, -1])
        interior = np.median(tile[h//5:4*h//5, w//5:4*w//5])
        if not all(interior - np.median(edge) >= 13 for edge in borders):
            return None
        row, col = divmod(index, grid.width)
        x, y = grid.xs[col], grid.ys[row]
        padx, pady = max(2, w//10), max(2, h//10)
        face = picture.crop((x+padx, y+pady, x+w-padx, y+h-pady))
        number = read_number(face, 3)
        board.append(number if number is not None and 0 <= number <= 8 else UNREAD)
    return tuple(board)


def adjacent(index, width, height):
    row, col = divmod(index, width)
    return {y*width+x for y in range(max(0, row-1), min(height, row+2))
            for x in range(max(0, col-1), min(width, col+2)) if (y, x) != (row, col)}


def forced_squares(board, width):
    """Return certain safe and mined squares, or no moves on conflicting clues."""
    hidden = {i for i, value in enumerate(board) if value == COVERED}
    if not width or len(board) % width:
        return set(), set()
    equations = {(frozenset(adjacent(i, width, len(board)//width) & hidden), clue)
                 for i, clue in enumerate(board) if clue >= 0}
    safe, mines = set(), set()
    while True:
        pending = {}
        for cells, count in equations:
            n = count - len(cells & mines)
            cells = cells - safe - mines
            if not 0 <= n <= len(cells) or pending.get(cells, n) != n:
                return set(), set()
            pending[cells] = n
        new_safe, new_mines = set(), set()
        for cells, n in pending.items():
            if n == 0:
                new_safe.update(cells)
            elif n == len(cells):
                new_mines.update(cells)
        if new_safe & new_mines:
            return set(), set()
        if new_safe or new_mines:
            safe.update(new_safe)
            mines.update(new_mines)
            continue
        # If one clue's unknown neighbors include another's, their difference
        # has exactly the difference in their remaining mine counts.
        active = [(cells, n) for cells, n in pending.items() if cells]
        extra = {(large-small, total-count) for small, count in active
                 for large, total in active if small < large}
        remaining = set(active)
        if extra <= remaining:
            return safe, mines
        equations = remaining | extra


class Minefield:
    def __init__(self):
        self.grid = None
        self.opened = False
        self.size = None
        self.pending = None
        self.sent_frame = None
        self.last_jpeg = None
        self.board = None
        self.stable = None
        self.stalled = None

    def click(self, index, frame):
        self.pending = index
        self.sent_frame = frame
        return "click", self.grid.center(*divmod(index, self.grid.width))

    def decide(self, obs, read_number):
        if np is None or not obs.image:
            return "skip", {}
        if self.sent_frame is not None:
            receipt = obs.last_action or {}
            applied = receipt.get("run_frame")
            if (receipt.get("tool") != "click" or not isinstance(applied, int)
                    or not self.sent_frame < applied <= obs.frame):
                return "skip", {}
            self.sent_frame = None
            if (receipt.get("ok") is not True or receipt.get("error")
                    or receipt.get("dropped") or receipt.get("replaced")):
                if self.board is None:
                    self.opened = False
                self.pending = self.stable = self.last_jpeg = None
                return "skip", {}
        if self.last_jpeg != obs.image or not self.opened:
            with Image.open(BytesIO(obs.image)) as original:
                if original.size != (obs.info["width"], obs.info["height"]):
                    self.board = self.stable = self.last_jpeg = None
                    return "skip", {}
                if self.size != original.size:
                    self.grid = self.stable = self.board = None
                    self.size = original.size
                picture = original.convert("RGB")
                gray = np.asarray(picture.convert("L"), dtype=np.int16)
            self.last_jpeg = bytes(obs.image)
            if not self.opened:
                grid = opening_grid(gray)
                if grid is not None and self.grid == grid:
                    self.opened = True
                    self.last_jpeg = None
                    return self.click(0, obs.frame)
                self.grid = grid
                return "skip", {}
            self.board = read_cells(self.grid, picture, gray, read_number) if self.grid else None
        board = self.board
        if self.stable != board:
            self.stable = board
            return "skip", {}
        if board is None or UNREAD in board or board == self.stalled:
            return "skip", {}
        if self.pending is not None:
            if board[self.pending] == COVERED:
                return "skip", {}
            self.pending = None
        safe, _ = forced_squares(board, self.grid.width)
        if not safe:
            self.stalled = board
            return "skip", {}
        return self.click(min(safe), obs.frame)
