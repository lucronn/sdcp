"""Resolve ambiguous minefield clicks from the fitted reader's visible clues."""

from collections import Counter
from fractions import Fraction
from io import BytesIO
from math import comb

import numpy as np
from PIL import Image

from gga.protocol import Action
from minefield import COVERED, adjacent, forced_squares
from sdcp_mine_restart import RecoverMinefield, RestartRouter
from sdcp_tile_digits import glyph_patch, probabilities


NODE_LIMIT = 16_000


def printed_total(jpeg, grid, reader):
    """Read the denominator of the mine counter directly below the grid."""
    pitch = float(np.median(np.diff(grid.ys)))
    left, top = grid.xs[0], grid.ys[-1] + 1
    with Image.open(BytesIO(jpeg)) as camera:
        line = camera.convert("L").crop((left, top, min(camera.width, left + round(4.5 * pitch)),
                                        min(camera.height, top + round(.72 * pitch))))
    gray = np.asarray(line)
    ink = gray < 140
    spans = np.flatnonzero(np.diff(np.r_[False, ink.any(axis=0), False])).reshape(-1, 2)
    for at, (start, stop) in enumerate(spans):
        if at < 2 or not 1 <= len(spans) - at - 1 <= 3 or stop - start > .24 * pitch:
            continue
        shape = ink[:, start:stop]
        ys = np.flatnonzero(shape.any(axis=1))
        if len(ys) < .30 * pitch:
            continue
        upper = np.where(shape[ys[:len(ys)//3]])[1]
        lower = np.where(shape[ys[-(len(ys)//3):]])[1]
        if upper.mean() - lower.mean() < .055 * pitch:
            continue
        digits = spans[at + 1:]
        if any(b - a > .22 * pitch for a, b in zip([stop, *digits[:-1, 1]], digits[:, 0])):
            continue
        patches = [glyph_patch(Image.fromarray(255 - gray[:, x0:x1])) for x0, x1 in digits]
        if any(patch is None for patch in patches):
            continue
        scores = probabilities(patches, reader.weights)
        chosen = scores.argmax(axis=1)
        if chosen[0] == 0 or np.any(scores.max(axis=1) < .90):
            continue
        total = int("".join(map(str, chosen)))
        if 0 < total < grid.width * (len(grid.ys) - 1):
            return total
    return None


def split_equations(equations):
    pending = list(equations.items())
    while pending:
        first, count = pending.pop()
        cells, rows = set(first), [(first, count)]
        again = True
        while again:
            connected = [row for row in pending if row[0] & cells]
            again = bool(connected)
            pending = [row for row in pending if not row[0] & cells]
            for neighbors, count in connected:
                cells.update(neighbors)
                rows.append((neighbors, count))
        yield cells, rows


def count_component(cells, equations, node_limit):
    degree = Counter(index for neighbors, _ in equations for index in neighbors)
    order = sorted(cells, key=lambda index: (-degree[index], index))
    bit = {index: 1 << i for i, index in enumerate(order)}
    rules = [(sum(bit[index] for index in neighbors), count) for neighbors, count in equations]
    todo = [((1 << len(cells)) - 1, 0)]
    ways, hits = Counter(), {index: Counter() for index in order}
    visited = 0
    while todo:
        visited += 1
        if visited > node_limit:
            return None
        free, mines = todo.pop()
        valid = True
        while valid:
            before = free
            for mask, count in rules:
                unknown = mask & free
                needed = count - (mask & mines).bit_count()
                if not 0 <= needed <= unknown.bit_count():
                    valid = False
                    break
                if needed == 0 or needed == unknown.bit_count():
                    free ^= unknown
                    if needed:
                        mines |= unknown
            if before == free:
                break
        if not valid:
            continue
        if free:
            branch = free & -free
            todo.extend(((free ^ branch, mines), (free ^ branch, mines | branch)))
            continue
        count = mines.bit_count()
        ways[count] += 1
        while mines:
            branch = mines & -mines
            hits[order[branch.bit_length() - 1]][count] += 1
            mines ^= branch
    return ways, hits, visited


def convolve(left, right, limit):
    result = Counter()
    for a, m in left.items():
        for b, n in right.items():
            if a + b <= limit:
                result[a + b] += m * n
    return result


def frontier(board, width, total):
    """Return a proven reveal or an adjacent guess from feasible arrangements."""
    wide = len(board) // width
    covered = {i for i, value in enumerate(board) if value == COVERED}
    _, known = forced_squares(board, width)
    unknown = covered - known
    equations = {}
    for index, clue in enumerate(board):
        if clue < 0:
            continue
        near = adjacent(index, width, wide)
        residual = clue - len(near & known)
        cells = frozenset(near & unknown)
        if not 0 <= residual <= len(cells) or equations.get(cells, residual) != residual:
            return None, "inconsistent", 0
        if cells:
            equations[cells] = residual
    components, visited = [], 0
    for cells, rules in split_equations(equations):
        result = count_component(cells, rules, NODE_LIMIT - visited)
        if result is None:
            return None, "bounded", NODE_LIMIT
        ways, hits, nodes = result
        visited += nodes
        if not ways:
            return None, "inconsistent", visited
        components.append((ways, hits))
    if not components:
        return None, "no-frontier", visited

    risk = {}
    if total is None:
        for ways, hits in components:
            denominator = sum(ways.values())
            risk.update((index, Fraction(sum(values.values()), denominator)) for index, values in hits.items())
    else:
        budget = total - len(known)
        if not 0 <= budget <= len(unknown):
            return None, "inconsistent-budget", visited
        outside = unknown - {i for _, hits in components for i in hits}
        outside_counts = {k: comb(len(outside), k) for k in range(min(budget, len(outside)) + 1)}
        prefix, suffix = [{0: 1}], [outside_counts]
        for ways, _ in components:
            prefix.append(convolve(prefix[-1], ways, budget))
        for ways, _ in reversed(components):
            suffix.append(convolve(suffix[-1], ways, budget))
        denominator = sum(n * outside_counts.get(budget - k, 0) for k, n in prefix[-1].items())
        if not denominator:
            return None, "inconsistent-budget", visited
        if outside and prefix[-1].get(budget, 0) == denominator:
            risk.update((index, Fraction(0)) for index in outside)
        for i, (_, hits) in enumerate(components):
            other = convolve(prefix[i], suffix[len(components) - i - 1], budget)
            for index, values in hits.items():
                risk[index] = Fraction(sum(n * other.get(budget-k, 0) for k, n in values.items()), denominator)
    choices = [i for i, chance in risk.items() if chance < 1]
    if not choices:
        return None, "no-legal-guess", visited
    best = min(choices, key=lambda i: (risk[i], -len(adjacent(i, width, wide) & unknown), i))
    label = "frontier-proved" if risk[best] == 0 else "frontier-counted"
    return best, label, visited


class FrontierMinefield(RecoverMinefield):
    def __init__(self, parent, read_budget):
        self.read_budget = read_budget
        super().__init__(parent, "fitted")

    def step(self, obs, tools):
        action = super().step(obs, tools)
        if action is None or action.meta.get("clue_move") != "frontier":
            return action
        total = printed_total(obs.image, self.grid, self.reader) if self.read_budget else None
        index, label, nodes = frontier(self.last_board, self.grid.width, total)
        meta = action.meta | {"mine_frontier": {"outcome": label, "nodes": nodes, "total": total}}
        if index is None:
            return Action(action.tool, action.params, meta)
        self.pending = index, obs.frame
        params = self.grid.center(*divmod(index, self.grid.width))
        return Action("click", params, meta | {"clue_move": label})


class FrontierRouter(RestartRouter):
    def __init__(self, parent, weights, read_budget):
        super().__init__(parent, weights, "fitted")
        self.mine = FrontierMinefield(self.mine.parent, read_budget)
