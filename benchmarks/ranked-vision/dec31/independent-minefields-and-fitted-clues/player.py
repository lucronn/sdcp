"""Read a covered grid and follow the documented controls of an independent mine game."""

from io import BytesIO
import re

import numpy as np
from PIL import Image

from gga.protocol import Action
from sdcp_flat_minefield import uniform_grid
from sdcp_frontier_math import frontier
from sdcp_mine_footer import flag_balance, help_control, visible_flags
from sdcp_puzzle_router import active
from sdcp_puzzle_transfer import TransferRouter
from sdcp_tile_digits import TileDigits, glyph_patch, probabilities
from sdcp_transfer_geometry import COVERED, UNREAD, TileReadings, adjacent, forced_squares, opening_grid, read_cells


EASY = re.compile(r"\b(?:select|choose|click)\s+(?:the\s+)?easy\b", re.I)
HINT = re.compile(r"\bquestion.mark button\b[^.]{0,55}\bhint\b", re.I)


class CameraDigits:
    def __init__(self):
        self.reader = TileDigits()

    def read_number(self, cell, side):
        original = self.reader.read_number(cell, side)
        if original is not None:
            return original
        gray = np.asarray(cell.convert("L"), dtype=np.int16)
        corners = gray[np.ix_([1, cell.height - 2], [1, cell.width - 2])]
        ink = np.abs(gray - np.median(corners))
        if float(np.percentile(ink, 95)) < 24:
            return None
        strong = ink >= max(28, .48 * ink.max())
        yy, xx = np.nonzero(strong)
        if not len(xx) or xx.min() == 0 or yy.min() == 0 or xx.max() >= cell.width - 1 or yy.max() >= cell.height - 1:
            return None
        if not .14 * cell.height <= np.ptp(yy) <= .9 * cell.height or np.ptp(xx) > .82 * np.ptp(yy):
            return None
        patch = glyph_patch(Image.fromarray(np.uint8(strong * 255)))
        score = probabilities([patch], self.reader.weights)[0]
        digit = int(score.argmax())
        return digit if 0 < digit < min(9, side * side) and score[digit] >= .93 else None


def orange(pixels):
    r, g, b = np.moveaxis(pixels, -1, 0)
    return (r >= 185) & (r-g >= 45) & (r-b >= 58)


def easy_button(picture, grid):
    pitch = int(np.median(np.diff(grid.xs)))
    origin = grid.xs[-1]
    filled = orange(np.asarray(picture, dtype=np.int16)[:, origin:])
    rows = np.flatnonzero(filled.sum(axis=1) >= 6 * pitch)
    if len(rows) < pitch:
        return None
    first = int(rows[0])
    for y in range(first, min(first + max(3, pitch // 4), picture.height)):
        spans = np.flatnonzero(np.diff(np.r_[False, filled[y], False])).reshape(-1, 2)
        buttons = [(int(x), int(right)) for x, right in spans if 2 * pitch < right - x < 6 * pitch]
        if len(buttons) != 2:
            continue
        (x, right), (second, end) = buttons
        if not 0 < second - right <= pitch//2 or right - x >= end - second:
            continue
        center = (x + right) // 2
        band = filled[first:first + 2*pitch, center]
        if band.sum() >= pitch:
            return {"x":origin + center, "y":first + round(.8 * pitch)}
    return None


def canvas_ready(picture, grid):
    pitch = int(np.median(np.diff(grid.xs)))
    colored = orange(np.asarray(picture, dtype=np.int16)[:, grid.xs[-1]:]).sum(axis=1)
    active_rows = np.flatnonzero(colored > 3 * pitch)
    if len(active_rows) < 2 * pitch:
        return False
    top, bottom = int(active_rows[0]), int(active_rows[-1])
    return int(colored[top+2:top+pitch//2].max()) < .68 * colored[bottom-pitch//2:bottom-2].max()


def canvas_board(picture, grid, reader):
    rgb = np.asarray(picture, dtype=np.int16)
    board = []
    for top, bottom in zip(grid.ys, grid.ys[1:]):
        for left, right in zip(grid.xs, grid.xs[1:]):
            sample = rgb[top+3:bottom-3, left+3:right-3]
            background = np.median(sample.reshape(-1, 3), axis=0)
            if orange(background) or (205 <= background.min() and background.max() <= 230
                                      and np.ptp(background) <= 12):
                board.append(COVERED)
            elif background.min() >= 241:
                # The font sits close to an edge of some 20-pixel cells. Keep
                # the inner one-pixel margin observed on the rendered seams.
                crop = picture.crop((left+1, top+1, right-1, bottom-1))
                number = reader.read_number(crop, 3)
                board.append(number if number is not None else UNREAD)
            else:
                board.append(UNREAD)
    return tuple(board)


def isolated_square(board, hidden, width, established_mines):
    height = len(board) // width
    clues = [(i // width, i % width) for i, value in enumerate(board) if value >= 0]
    if not clues:
        return None
    options = []
    for cell in hidden - established_mines:
        near = adjacent(cell, width, height)
        if near <= hidden:
            y, x = divmod(cell, width)
            distance = min(abs(cy-y)+abs(cx-x) for cy, cx in clues)
            options.append((len(near), -distance, cell))
    return min(options)[2] if options else None


class Board:
    def __init__(self, exact):
        self.exact = exact
        self.reader = CameraDigits()
        self.read_number = self.reader.read_number
        self.reset()

    def reset(self):
        self.grid = self.menu_grid = self.picture = self.board = self.latest = None
        self.pending = self.hint_pending = self.issued = None
        self.started = self.start_clicked = self.hint_disabled = self.retried_opening = False
        self.flags = frozenset()
        self.total = None
        self.canvas_probes = 0
        self.saved = TileReadings()

    def step_receipt(self, obs):
        if self.issued is None:
            return
        receipt = obs.last_action or {}
        if (receipt.get("tool") != "click" or receipt.get("ok") is not True
                or receipt.get("frame") != obs.frame or not self.issued < obs.frame
                or receipt.get("error") or receipt.get("dropped") or receipt.get("replaced")):
            self.pending = self.hint_pending = None
            self.hint_disabled = True
        self.issued = None

    def click(self, obs, index, reason):
        self.pending = index, obs.frame
        self.issued = obs.frame
        self.started = True
        return Action("click", self.grid.center(*divmod(index, self.grid.width)),
                      {"frontier_transfer":reason}), reason

    def decide(self, obs):
        self.step_receipt(obs)
        if active(obs):
            return Action("skip"), "hold"
        controls = str(obs.info.get("controls") or "")
        canvas = bool(EASY.search(controls))
        hint_enabled = bool(HINT.search(controls)) and not self.hint_disabled and not canvas
        if obs.image != self.latest:
            self.latest = bytes(obs.image)
            with Image.open(BytesIO(obs.image)) as source:
                if source.size != (obs.info["width"], obs.info["height"]):
                    return None, "viewport"
                picture = source.convert("RGB")
            self.picture = picture
            self.gray = np.asarray(picture.convert("L"), dtype=np.int16)
            if self.grid is None:
                if canvas:
                    grid = self.menu_grid or uniform_grid(picture)
                    if grid is not None:
                        button = None if self.start_clicked else easy_button(picture, grid)
                        if button is not None and not self.start_clicked:
                            self.menu_grid = grid
                            self.start_clicked, self.issued = True, obs.frame
                            return Action("click", button, {"frontier_transfer":"difficulty"}), "difficulty"
                        if self.start_clicked and canvas_ready(picture, grid):
                            self.grid = grid
                else:
                    self.grid = opening_grid(self.gray)
            if self.grid is not None:
                if canvas:
                    self.board = canvas_board(picture, self.grid, self.reader)
                else:
                    self.board = read_cells(self.grid, picture, self.gray, self.read_number, self.saved)
        if self.grid is None or self.board is None:
            return (Action("skip"), "await-grid") if self.start_clicked else (None, "grid-decline")
        board = self.board
        if self.pending is not None:
            index, at = self.pending
            if board[index] == COVERED:
                if (canvas and obs.frame - at > 16 and not self.retried_opening
                        and all(value == COVERED for value in board)):
                    self.retried_opening = True
                    return self.click(obs, index, "opening-retry")
                return Action("skip"), "await-reveal" if obs.frame - at <= 16 else "unconfirmed-reveal"
            self.pending = None
        hidden = {i for i, value in enumerate(board) if value == COVERED}
        if not self.started and len(hidden) == len(board):
            if not canvas:
                self.total = flag_balance(self.gray, self.grid)
            return self.click(obs, 0, "opening")
        if UNREAD in board or not hidden:
            return Action("skip"), "unread-or-clear"

        if self.hint_pending is not None:
            before_credit, before_flags, before_balance, issued = self.hint_pending
            new_flags = visible_flags(self.grid, self.picture, board)
            credit = help_control(self.picture, self.gray, self.grid, self.read_number)
            balance = flag_balance(self.gray, self.grid)
            if (credit is not None and credit[0] == before_credit - 1 and before_flags < new_flags
                    and len(new_flags - before_flags) == 1 and balance == before_balance - 1):
                self.flags = new_flags
                self.hint_pending = None
            else:
                if obs.frame - issued > 16:
                    self.hint_disabled = True
                    self.hint_pending = None
                return Action("skip"), "await-hint"

        safe, mines = forced_squares(board, self.grid.width, self.flags)
        if safe:
            return self.click(obs, min(safe), "subset")
        if self.total is not None and len(hidden) == self.total:
            return Action("skip"), "clear"
        if self.exact:
            idx, proof, _ = frontier(board, self.grid.width, self.total, self.flags)
            if proof == "frontier-proved":
                return self.click(obs, idx, "frontier-proof")
        if hint_enabled:
            hint = help_control(self.picture, self.gray, self.grid, self.read_number)
            balance = flag_balance(self.gray, self.grid)
            flags = visible_flags(self.grid, self.picture, board)
            if (hint is not None and hint[0] > 0 and flags == self.flags and self.total is not None
                    and balance == self.total - len(flags) and (hidden - mines)):
                credit, x, y = hint
                self.hint_pending = credit, flags, balance, obs.frame
                self.issued = obs.frame
                return Action("click", {"x":x, "y":y}, {"frontier_transfer":"hint"}), "hint"
        if canvas and self.canvas_probes < 2:
            index = isolated_square(board, hidden, self.grid.width, mines)
            if index is not None:
                self.canvas_probes += 1
                return self.click(obs, index, "isolated-probe")
        return Action("skip"), "no-proof"


class FrontierTransfer(TransferRouter):
    def __init__(self, parent, weights, fitted, *, exact):
        super().__init__(parent, weights, fitted)
        self.miner = Board(exact)
