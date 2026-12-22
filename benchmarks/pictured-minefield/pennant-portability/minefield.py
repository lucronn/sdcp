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


def pennant(rows, cols):
    """A right-facing pennant is taller at the pole than at the tip."""
    width = cols.max() - cols.min() + 1
    near = rows[cols < cols.min() + max(2, width // 3)]
    far = rows[cols > cols.max() - max(2, width // 3)]
    return bool(len(near) and len(far) and np.ptp(near) >= max(3, 1.4 * np.ptp(far)))


def red_ink(rgb):
    return (rgb[:, :, 0] - rgb[:, :, 1] > 48) & (rgb[:, :, 0] - rgb[:, :, 2] > 50)


def pennant_mask(ink):
    """Normalize only the observed red silhouette, independently of its tile position."""
    rows, cols = np.nonzero(ink)
    if len(rows) < 8:
        return None
    tight = ink[rows.min():rows.max()+1, cols.min():cols.max()+1]
    image = Image.fromarray(tight.astype(np.uint8) * 255)
    return np.asarray(image.resize((16, 16), Image.Resampling.BOX)) >= 128


def visible_flags(grid, picture, board, button=None):
    """Locate small red pennants on raised squares, excluding all revealed numbers."""
    red = red_ink(np.asarray(picture, dtype=np.int16))
    flags = set()
    reference = None
    if button is not None:
        _, x, y = button
        radius = int(np.median(np.diff(grid.ys)) * .4)
        reference = pennant_mask(red[max(0, y-radius):y+radius+1, max(0, x-radius):x+radius+1])
    for index, tile in enumerate(grid.tiles(red)):
        if board[index] != COVERED:
            continue
        rows, cols = np.nonzero(tile)
        if not len(rows):
            continue
        h, w = tile.shape
        if not (.035*h*w <= len(rows) <= .18*h*w and pennant(rows, cols)):
            continue
        inside = min(rows.min()/h, (h-1-rows.max())/h, cols.min()/w, (w-1-cols.max())/w)
        if (cols.min() >= .12*w and cols.max() < .88*w
                and rows.min() >= .12*h and rows.max() < .88*h):
            flags.add(index)
        elif reference is not None and inside >= 1/12:
            silhouette = pennant_mask(tile)
            if silhouette is not None and np.count_nonzero(silhouette != reference) <= .16*reference.size:
                flags.add(index)
    return frozenset(flags)


def bevel_direction(profile, center, near, far, face):
    """Read the first contrasting stripe on the two sides of a button."""
    if center < far or center + far >= len(profile):
        return 0
    distances = np.arange(near, far + 1)
    sides = []
    for sign in (-1, 1):
        differences = profile[center + sign * distances] - face
        runs = spans(np.abs(differences) >= 13)
        band = next(((lo, hi) for lo, hi in runs if hi - lo >= 2), None)
        if band is None:
            return 0
        lo, hi = band
        sides.append(int(np.sign(np.median(differences[lo:hi]))))
    return sides[0] if sides[0] == -sides[1] else 0


def flag_button(picture, gray, grid):
    """Find a pennant below the field and read both axes of its bevel."""
    pitch = int(np.median(np.diff(grid.ys)))
    top = max(0, grid.ys[-1])
    left = max(0, grid.xs[0] - pitch)
    right = min(picture.width, grid.xs[-1] + pitch)
    bottom = min(picture.height, top + 2 * pitch)
    if pitch < 12 or bottom <= top or right <= left:
        return None
    mask = red_ink(np.asarray(picture.crop((left, top, right, bottom)), dtype=np.int16))
    buttons = []
    for lo, hi in spans(mask.any(axis=0)):
        if not .15 * pitch <= hi - lo <= .7 * pitch:
            continue
        rows, cols = np.nonzero(mask[:, lo:hi])
        if not (.12 * pitch <= np.ptp(rows) + 1 <= .55 * pitch and pennant(rows, cols)):
            continue
        x = int(left + (lo + hi - 1) // 2)
        y = int(top + (rows.min() + rows.max()) // 2)
        radius = max(2, pitch // 8)
        interior = gray[max(0, y-radius):y+radius+1, max(0, x-pitch//2):x+pitch//2+1]
        face = np.median(interior)
        horizontal = bevel_direction(np.median(gray[y-radius:y+radius+1], axis=0),
                                     x, pitch//2, 3*pitch//2, face)
        vertical = bevel_direction(np.median(gray[:, x-radius:x+radius+1], axis=1),
                                   y, pitch//4, 3*pitch//4, face)
        if horizontal and horizontal == vertical:
            buttons.append((horizontal < 0, x, y))
    return buttons[0] if len(buttons) == 1 else None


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
        self.button = None
        self.mark_board = None
        self.mark_anchor = None
        self.mode_sent = False
        self.mark_target = None
        self.mark_failed = False

    def mark(self, board, frame):
        if (self.mark_failed or board != self.mark_board or self.button is None
                or self.button[1:] != self.mark_anchor):
            return "skip", {}
        pressed, x, y = self.button
        if self.mark_target is not None:
            if self.flags != self.confirmed_flags | {self.mark_target}:
                return "skip", {}
            self.confirmed_flags = self.flags
            self.mark_target = None
        if self.flags != self.confirmed_flags:
            return "skip", {}
        remaining = [i for i, value in enumerate(board) if value == COVERED and i not in self.flags]
        if not remaining:
            return "skip", {}
        if not pressed:
            if self.mode_sent:
                return "skip", {}
            self.mode_sent = True
            self.sent_frame = frame
            return "click", {"x": x, "y": y}
        self.mode_sent = False
        self.mark_target = remaining[0]
        self.sent_frame = frame
        return "click", self.grid.center(*divmod(self.mark_target, self.grid.width))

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
                if self.mark_board is not None:
                    self.mark_failed = True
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
                    if self.mark_board is not None:
                        self.mark_failed = True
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
            self.button = flag_button(picture, gray, self.grid) if self.board else None
            self.flags = visible_flags(self.grid, picture, self.board, self.button) if self.board else None
            self.help = help_control(picture, gray, self.grid, read_number) if self.board else None
        board = self.board
        seen = (board, self.flags, self.help, self.button)
        if self.stable != seen:
            self.stable = seen
            return "skip", {}
        if board is None or UNREAD in board or seen == self.stalled:
            return "skip", {}
        if self.mark_board is not None:
            return self.mark(board, obs.frame)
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
        if (mines - self.flags and len(mines) == board.count(COVERED)
                and self.button and not self.button[0]):
            self.mark_board = board
            self.mark_anchor = self.button[1:]
            return self.mark(board, obs.frame)
        self.stalled = seen
        if (self.help and self.help[0] > 0 and self.confirmed_flags <= mines
                and board.count(COVERED) > len(mines)):
            self.spent_from, x, y = self.help
            self.sent_frame = obs.frame
            return "click", {"x": x, "y": y}
        return "skip", {}
