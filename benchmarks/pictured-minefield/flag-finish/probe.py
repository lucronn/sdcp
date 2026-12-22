"""Follow the visible flag button on one previously solved external practice board."""

from hashlib import sha256
from io import BytesIO

import numpy as np
from PIL import Image

from minefield import COVERED, Minefield, forced_squares, read_cells, visible_flags

SOLVED_PICTURE = "6f79563c4727d7df55019a501f13e886b7fa74ef27772ccab30249f56bc40355"


class FlagFinishProbe(Minefield):
    def __init__(self):
        super().__init__()
        self.probing = False
        self.finished = False
        self.waiting = None
        self.press_frame = None
        self.received = False

    def press(self, kind, params, frame):
        self.waiting = kind
        self.press_frame = frame
        self.received = False
        return "click", params

    def decide(self, obs, read_number):
        if self.finished or not obs.image:
            return "skip", {}
        if not self.probing:
            if sha256(obs.image).hexdigest() != SOLVED_PICTURE:
                return super().decide(obs, read_number)
            self.probing = True

        if self.waiting is not None and not self.received:
            receipt = obs.last_action or {}
            applied = receipt.get("run_frame")
            if (receipt.get("tool") != "click" or not isinstance(applied, int)
                    or not self.press_frame < applied <= obs.frame):
                return "skip", {}
            if (receipt.get("ok") is not True or receipt.get("error")
                    or receipt.get("replaced") or receipt.get("dropped")):
                self.finished = True
                return "skip", {}
            self.received = True
        if self.waiting is not None and obs.frame < self.press_frame + 12:
            return "skip", {}

        with Image.open(BytesIO(obs.image)) as original:
            if original.size != (900, 760) or not self.grid:
                self.finished = True
                return "skip", {}
            picture = original.convert("RGB")
        gray = np.asarray(picture.convert("L"), dtype=np.int16)
        board = read_cells(self.grid, picture, gray, read_number)
        if board is None or board.count(COVERED) != 20:
            return "skip", {}
        flags = visible_flags(self.grid, picture, board)
        # This rectangle and button center are diagnostic landmarks on the known board.
        button = np.asarray(picture.crop((201, 631, 299, 669)), dtype=np.int16)
        if self.waiting is None:
            covered = {i for i, value in enumerate(board) if value == COVERED}
            safe, mines = forced_squares(board, self.grid.width, flags)
            if len(flags) != 3 or safe or mines != covered:
                self.finished = True
                return "skip", {}
            self.solved = board
            self.mines = mines
            self.seen_flags = flags
            self.button_before = button
            return self.press("mode", {"x": 250, "y": 650}, obs.frame)
        if board != self.solved:
            return "skip", {}
        changed_mode = np.abs(button - self.button_before).mean() > 2
        if self.waiting == "mode":
            if flags != self.seen_flags:
                return "skip", {}
            self.changed_on_press = changed_mode
        else:
            expected = self.seen_flags | {self.waiting}
            if flags != expected:
                return "skip", {}
            self.seen_flags = flags
            if flags == self.mines:
                self.finished = True
                return "skip", {}
            if self.changed_on_press and not changed_mode:
                return self.press("mode", {"x": 250, "y": 650}, obs.frame)
        index = min(self.mines - flags)
        row, column = divmod(index, self.grid.width)
        return self.press(index, self.grid.center(row, column), obs.frame)
