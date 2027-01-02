"""Keep visible tile identities through a confirmed sequence of sliding moves."""

from collections import deque
from io import BytesIO
import re

import numpy as np
from PIL import Image

from gga.protocol import Action
from sdcp_ordered_core import (coalesce_slides, line_outcomes, ordered_board, ordered_grids, ordered_input,
                               ordered_line_controls, ordered_route, plan_line_clicks)
from sdcp_tile_board import NUMBER_RANGE, TileBoardPlayer as Parent
from sdcp_tile_digits import tile_glyphs
from sdcp_whole_tile import label_patch


GOAL = tuple(range(1, 16)) + (0,)


def cell_images(image, grid, scale):
    xs, ys = ([round(value * factor) for value in axis] for axis, factor in zip(grid, scale))
    half = round(0.36 * min(xs[1] - xs[0], ys[1] - ys[0]))
    return [image.crop((x - half, y - half, x + half + 1, y + half + 1)) for y in ys for x in xs]


def solvable(board):
    # An ordinary slide preserves the solvable parity from the printed board.
    inversions = sum(a > b for i, a in enumerate(board) if a for b in board[i + 1:] if b)
    return (inversions + 3 - board.index(0) // 4) % 2 == 0


class TileCamera:
    def __init__(self):
        self.bank = self.grid = None
        self.previous = self.board = None

    def observe(self, jpeg, thumbnail, digits):
        if jpeg == self.previous:
            return self.board
        self.previous = jpeg
        with Image.open(BytesIO(jpeg)) as decoded:
            image = decoded.convert("RGB")
        self.board = self.anchor(image, thumbnail(), digits) if self.bank is None else self.read(image)
        return self.board

    def anchor(self, image, thumbnail, digits):
        scale = image.width / thumbnail.width, image.height / thumbnail.height
        possible = []
        for grid in ordered_grids(thumbnail):
            if len(grid[0]) != 4:
                continue
            board = ordered_board(thumbnail, grid, digits.read_number)
            if board is None or not solvable(board):
                continue
            cells = cell_images(image, grid, scale)
            if tuple(digits.read_number(cell, 4) for cell in cells) != board:
                continue
            patches = [label_patch(cells[board.index(n)]) for n in range(1, 16)]
            if any(patch is None for patch in patches):
                continue
            possible.append((grid, board, np.asarray(patches, dtype=np.int16)))
        if not possible or any(entry[1] != possible[0][1] for entry in possible[1:]):
            return None
        self.grid, board, self.bank = possible[0]
        self.resolution = thumbnail.size
        return board

    def read(self, image):
        scale = image.width / self.resolution[0], image.height / self.resolution[1]
        board = []
        for cell in cell_images(image, self.grid, scale):
            patch = label_patch(cell)
            if patch is None:
                if tile_glyphs(cell) != ():
                    return None
                board.append(0)
                continue
            distances = np.abs(self.bank - patch).mean(axis=(1, 2)) / 255
            best, runner_up = np.argsort(distances)[:2]
            if distances[best] > 0.16 or distances[runner_up] - distances[best] < 0.012:
                return None
            board.append(int(best) + 1)
        result = tuple(board)
        return result if len(set(result)) == 16 and solvable(result) else None


class TileBoardPlayer(Parent):
    def clear_board(self):
        super().clear_board()
        self.camera = TileCamera()
        self.moves = deque()
        self.pending = self.unexpected = self.started = None
        self.acknowledged = self.anchor_attempts = self.confirmed = 0
        self.guard = self.line_clicks = False

    def new_brief(self, brief, tools):
        super().new_brief(brief, tools)
        controls, objective, _, _ = brief
        number_range = NUMBER_RANGE.search(objective)
        self.guard = bool(self.choices and number_range and re.search(r"\b15\b", number_range.group())
                          and ordered_input(controls) == "click")
        self.line_clicks = self.guard and ordered_line_controls(controls)

    def step(self, obs, tools):
        info = obs.info or {}
        brief = (str(info.get("controls") or "").lower(), str(info.get("description") or "").lower(),
                 info.get("width"), info.get("height"))
        restarted = any(drop.get("code") in ("reload", "relaunch") for drop in (obs.last_action or {}).get("dropped", []))
        if restarted or obs.elapsed_s < self.elapsed or (self.brief is not None and self.brief != brief):
            self.reset_game()
        self.elapsed = obs.elapsed_s
        if self.brief is None:
            self.new_brief(brief, tools)
        if not self.guard:
            return super().step(obs, tools)
        return self.slide(obs, tools, min(1024, int(brief[2])))

    def slide(self, obs, tools, width):
        previous = obs.last_action or {}
        if self.pending and previous.get("tool") == "click" and previous.get("frame") == obs.frame:
            received = previous.get("received_frame")
            self.acknowledged = (previous.get("ok") is True and not previous.get("error") and not previous.get("dropped")
                                 and type(received) is int and self.pending[2] <= received < obs.frame)
        if obs.program_left_s > 0:
            return Action("skip")
        board = self.camera.observe(obs.image, lambda: self.choices[0].thumbnail(obs.image, width), self.digits)
        if self.camera.bank is None:
            self.anchor_attempts += 1
            if self.anchor_attempts >= 5:
                return self.vision.step(obs, tools)
        if board is None:
            return Action("skip")
        if self.started is None:
            self.started = obs.frame
            self.vision.reset_game()
        if self.pending:
            before, expected, frame = self.pending
            if board == expected and self.acknowledged:
                self.moves.popleft()
                self.confirmed += 1
            elif obs.frame - frame < 20 or (board != before and board != self.unexpected):
                self.unexpected = board
                return Action("skip")
            else:
                # Contradicted or undelivered move. Replan from a settled read.
                self.line_clicks = False
                self.moves.clear()
            self.pending = self.unexpected = None
        if board == GOAL:
            return Action("skip")
        if not self.moves:
            moves = ordered_route(board, 4)
            if not moves:
                return Action("skip")
            self.moves.extend(plan_line_clicks(board, 4, coalesce_slides(board, moves)) if self.line_clicks else moves)
        cell = self.moves[0]
        expected = dict(line_outcomes(board, 4)).get(cell)
        if expected is None:
            self.moves.clear()
            return Action("skip")
        self.pending = board, expected, obs.frame
        self.acknowledged = False
        xs, ys = self.camera.grid
        position = dict(x=round(xs[cell % 4] * obs.info["width"] / self.camera.resolution[0]),
                        y=round(ys[cell // 4] * obs.info["height"] / self.camera.resolution[1]))
        return Action("click", position, meta={"sliding_board": "pictured_labels", "confirmed_slides": self.confirmed})
