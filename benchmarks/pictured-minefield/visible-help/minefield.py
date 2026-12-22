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


def forced_squares(board, width, flagged=frozenset()):
    """Return certain safe and mined squares, or no moves on conflicting clues."""
    hidden = {i for i, value in enumerate(board) if value == COVERED}
    if not width or len(board) % width:
        return set(), set()
    equations = {(frozenset(adjacent(i, width, len(board)//width) & hidden), clue)
                 for i, clue in enumerate(board) if clue >= 0}
    if not flagged <= hidden:
        return set(), set()
    safe, mines = set(), set(flagged)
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


def spans(bits):
    """Half-open intervals of columns or rows containing ink."""
    edges = np.diff(np.r_[False, bits, False].astype(np.int8))
    return list(zip(np.flatnonzero(edges == 1), np.flatnonzero(edges == -1)))


def help_control(picture, gray, grid, read_number):
    """Read a printed '? = n' under the grid. Coordinates come from the glyphs."""
    pitch = int(np.median(np.diff(grid.ys)))
    top = grid.ys[-1] + pitch // 8
    left = max(0, grid.xs[0] - pitch // 2)
    strip = gray[top:top + 3*pitch//2, left:grid.xs[-1] + pitch//2]
    if not strip.size:
        return None
    ink = strip < min(105, int(np.median(strip)) - 65)
    columns = spans(ink.any(axis=0))
    matches = []
    for question, equals, digit in zip(columns, columns[1:], columns[2:]):
        group = [ink[:, x:right] for x, right in (question, equals, digit)]
        q, e, n = [spans(mask.any(axis=1)) for mask in group]
        if len(q) != 2 or len(e) != 2 or len(n) != 1:
            continue
        height = q[1][1] - q[0][0]
        if not pitch//5 <= height <= pitch*2//3:
            continue
        # A question mark has a hook above a small, separate dot. Both strokes
        # of an equals sign are broad horizontal bars centered on the writing.
        dot = group[0][slice(*q[1])]
        if q[1][1]-q[1][0] > height*.32 or dot.any(axis=0).sum() > group[0].shape[1]*.65:
            continue
        if any(end-start > height*.24 or group[1][start:end].mean() < .75 for start,end in e):
            continue
        if not (q[0][0] < e[0][0] < e[1][1] < q[1][1] and abs(n[0][0]-q[0][0]) <= height*.25):
            continue
        if not (0 < equals[0]-question[1] < 1.8*height and 0 < digit[0]-equals[1] < 1.8*height):
            continue
        x, right = digit
        y, bottom = n[0]
        pad = max(2, height//4)
        face = picture.crop((left+x-pad, top+y-pad, left+right+pad, top+bottom+pad))
        # The board digit reader's vocabulary starts at one. A genuine zero
        # has separated stems across its middle and joined top and bottom.
        mask = group[2][y:bottom]
        rows = mask.shape[0]
        middle = mask[rows//3:-rows//3]
        ring = len(middle) and all(len(spans(line)) == 2 for line in middle)
        zero = ring and mask[:max(1, rows//4),mask.shape[1]//2].any() and mask[-max(1, rows//4):,mask.shape[1]//2].any()
        balance = 0 if zero else read_number(face, 3)
        if balance is not None and 0 <= balance <= 3:
            matches.append((balance, int(left+sum(equals)//2), int(top+(e[0][0]+e[1][1])//2)))
    return matches[0] if len(matches) == 1 else None


def visible_flags(grid, picture, board):
    """Locate small red pennants on raised squares, excluding all revealed numbers."""
    rgb = np.asarray(picture, dtype=np.int16)
    red = (rgb[:,:,0] - rgb[:,:,1] > 48) & (rgb[:,:,0] - rgb[:,:,2] > 50)
    flags = set()
    for index, tile in enumerate(grid.tiles(red)):
        if board[index] != COVERED:
            continue
        rows, cols = np.nonzero(tile)
        if not len(rows):
            continue
        h,w = tile.shape
        if not (.035*h*w <= len(rows) <= .18*h*w and cols.min() >= .12*w and cols.max() < .88*w
                and rows.min() >= .12*h and rows.max() < .88*h):
            continue
        # The pole end is taller than the tip on a right-facing pennant.
        width = cols.max()-cols.min()+1
        near = rows[cols < cols.min()+max(2,width//3)]
        far = rows[cols > cols.max()-max(2,width//3)]
        if len(near) and len(far) and np.ptp(near) >= max(3, 1.4*np.ptp(far)):
            flags.add(index)
    return frozenset(flags)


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
        self.confirmed_flags = frozenset()
        self.flags = None
        self.help = None
        self.spent_from = None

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
                if self.spent_from is not None:
                    self.stalled = self.stable
                    self.spent_from = None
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
            self.flags = visible_flags(self.grid, picture, self.board) if self.board else None
            self.help = help_control(picture, gray, self.grid, read_number) if self.board else None
        board = self.board
        seen = (board, self.flags, self.help)
        if self.stable != seen:
            self.stable = seen
            return "skip", {}
        if board is None or UNREAD in board or seen == self.stalled:
            return "skip", {}
        if self.pending is not None:
            if board[self.pending] == COVERED:
                return "skip", {}
            self.pending = None
        if self.spent_from is not None:
            if not (self.help and self.help[0] == self.spent_from - 1
                    and self.confirmed_flags < self.flags and len(self.flags-self.confirmed_flags) == 1):
                return "skip", {}
            self.confirmed_flags = self.flags
            self.spent_from = None
        if self.flags != self.confirmed_flags:
            return "skip", {}
        safe, mines = forced_squares(board, self.grid.width, self.confirmed_flags)
        if safe:
            return self.click(min(safe), obs.frame)
        self.stalled = seen
        if (self.help and self.help[0] > 0 and self.confirmed_flags <= mines
                and board.count(COVERED) > len(mines)):
            self.spent_from, x, y = self.help
            self.sent_frame = obs.frame
            return "click", {"x": x, "y": y}
        return "skip", {}
