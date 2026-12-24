"""Play a gravity-based disc game from the pictured board and the written controls."""

from functools import lru_cache
from itertools import groupby
import re

try:
    import numpy as np
except ModuleNotFoundError as error:
    if error.name != "numpy":
        raise
    np = None

ORDER = (3, 2, 4, 1, 5, 0, 6)
COLUMNS = tuple(63 << (7 * x) for x in range(7))
PLAYABLE = sum(COLUMNS)
DIRECTIONS = (1, 6, 7, 8)


@lru_cache(maxsize=64)
def column_rules(controls, goal):
    text = (controls + " " + goal).lower()
    return (
        all(
            re.search(pattern, text)
            for pattern in (
                r"\b(?:four|4)\b",
                r"\bcolumn",
                r"\b(?:drop|fall|lowest)\w*\b",
                r"\b(?:disc|disk|checker|counter|token|piece)s?\b",
                r"\b(?:click|tap)\b",
                r"\b(?:connect|align|line up|in a row)\b",
                r"\bdiagonal",
            )
        )
        and re.search(
            r"\b(?:you (?:go|move|play|drop) first|(?:your turn|play) on (?:the |an )?empty board)",
            text,
        )
        is not None
        and not re.search(
            r"\b(?:avoid|must not|do not|never)\s+(?:connect|align|make|form)|\byou (?:go|move|play) second",
            text,
        )
    )


def won(stones):
    for step in DIRECTIONS:
        pairs = stones & (stones >> step)
        if pairs & (pairs >> (2 * step)):
            return True
    return False


def legal_drops(occupied):
    return tuple(
        (column, (occupied + (1 << (7 * column))) & COLUMNS[column])
        for column in ORDER
        if not occupied & (32 << (7 * column))
    )


def threats(stones, empty):
    possible = 0
    for step in DIRECTIONS:
        ahead = (stones << step) & (stones << (2 * step))
        behind = (stones >> step) & (stones >> (2 * step))
        possible |= ahead & ((stones << (3 * step)) | (stones >> step))
        possible |= behind & ((stones >> (3 * step)) | (stones << step))
    return possible & empty


def choose_column(ours, theirs, depth=6):
    if won(ours) or won(theirs):
        return None

    def search(mine, other, remaining, alpha, beta):
        occupied = mine | other
        moves = legal_drops(occupied)
        if not moves:
            return 0
        available = PLAYABLE ^ occupied
        winning = threats(mine, available)
        if any(winning & stone for _, stone in moves):
            return 500 + remaining
        danger = threats(other, available)
        forced = [move for move in moves if danger & move[1]]
        if len(forced) > 1:
            return -499 - remaining
        if not remaining:
            center = (mine & COLUMNS[3]).bit_count() - (other & COLUMNS[3]).bit_count()
            return 3 * (winning.bit_count() - danger.bit_count()) + center
        best = -1000
        for _, stone in forced or moves:
            score = -search(other, mine | stone, remaining - 1, -beta, -alpha)
            best = max(best, score)
            alpha = max(alpha, score)
            if alpha >= beta:
                break
        return best

    moves = legal_drops(ours | theirs)
    for column, stone in moves:
        if won(ours | stone):
            return column
    best, choice = -1000, None
    for column, stone in moves:
        score = -search(theirs, ours | stone, depth - 1, -1000, -best)
        if score > best:
            best, choice = score, column
    return choice


def regular_axes(centers, count, min_step, max_step):
    for start in centers:
        for stop in centers:
            pitch = (stop - start) / (count - 1)
            if min_step <= pitch <= max_step:
                expected = [start + i * pitch for i in range(count)]
                axis = tuple(min(centers, key=lambda x: abs(x - v)) for v in expected)
                if all(
                    abs(x - v) < max(2, pitch * 0.09) for x, v in zip(axis, expected)
                ):
                    yield axis


def edge_axes(edges, vertical, count):
    projection = edges.sum(axis=0 if vertical else 1)
    cutoff = max(12, int((edges.shape[0] if vertical else edges.shape[1]) * 0.085))
    peaks = np.flatnonzero(projection >= cutoff).tolist()
    centers = []
    for _, run in groupby(enumerate(peaks), lambda p: p[1] - p[0]):
        cluster = [value for _, value in run]
        centers.append(max(cluster, key=projection.__getitem__))
    return list(regular_axes(centers, count, 12, min(edges.shape) / 5))


def board_grid(image, faces):
    """First look for intersecting cell borders, then for repeated disc faces."""
    rgb = np.asarray(image, dtype=np.int16)
    vertical = np.max(np.abs(np.diff(rgb, axis=1)), axis=2) >= 12
    horizontal = np.max(np.abs(np.diff(rgb, axis=0)), axis=2) >= 12
    best, grid = 0, None
    ys_all = edge_axes(horizontal, False, 7)
    for xs in edge_axes(vertical, True, 8):
        dx = (xs[-1] - xs[0]) / 7
        for ys in ys_all:
            dy = (ys[-1] - ys[0]) / 6
            if not 0.85 < dx / dy < 1.18:
                continue
            covers = [
                vertical[ys[0] : ys[-1], max(0, x - 2) : x + 3].any(axis=1).mean()
                for x in xs
            ]
            covers.extend(
                horizontal[max(0, y - 2) : y + 3, xs[0] : xs[-1]].any(axis=0).mean()
                for y in ys
            )
            if min(covers) < 0.3:
                continue
            quality = sum(covers)
            if quality > best:
                best = quality
                grid = (
                    tuple((a + b + 1) // 2 for a, b in zip(xs, xs[1:])),
                    tuple((a + b + 1) // 2 for a, b in zip(ys, ys[1:])),
                )
    if grid:
        return grid
    found = faces(image, 4)
    for size in sorted({s for _, _, s in found}, reverse=True):
        points = {(x, y) for x, y, s in found if 0.90 * size < s < size * 1.10}
        if not 42 <= len(points) <= 110:
            continue
        axes = []
        for dim, count in [(0, 7), (1, 6)]:
            groups = []
            for coord in sorted(p[dim] for p in points):
                if not groups or coord - groups[-1][0] > 0.15 * size:
                    groups.append([])
                groups[-1].append(coord)
            centers = [round(sum(g) / len(g)) for g in groups if len(g) >= 5]
            axes.append(list(regular_axes(centers, count, 0.9 * size, 2 * size)))
        for xs in axes[0]:
            for ys in axes[1]:
                if all(
                    any(
                        abs(x - a) < 0.15 * size and abs(y - b) < 0.15 * size
                        for a, b in points
                    )
                    for x in xs
                    for y in ys
                ):
                    return xs, ys
    return None


def cell_colors(image, grid):
    xs, ys = grid
    radius = max(1, round((xs[-1] - xs[0]) / 6 * 0.10))
    rgb = np.asarray(image)
    return np.array(
        [
            np.median(
                rgb[y - radius : y + radius + 1, x - radius : x + radius + 1],
                axis=(0, 1),
            )
            for x in xs
            for y in reversed(ys)
        ],
        dtype=np.int16,
    )


class ColumnGame:
    def __init__(self):
        self.grid = None
        self.empty = None
        self.ours = None
        self.theirs = None
        self.request = None
        self.confirmed = (0, 0)
        self.next_scan = 0

    def decide(self, obs, thumbnail, faces):
        if np is None:
            return "skip", {}
        if self.grid is None and obs.elapsed_s < self.next_scan:
            return "skip", {}
        image = thumbnail(obs.image, 600)
        if self.grid is None:
            self.next_scan = obs.elapsed_s + 0.6
            grid = board_grid(image, faces)
            if grid is None:
                return "skip", {}
            colors = cell_colors(image, grid)
            if np.ptp(colors, axis=0).max() > 32:
                return "skip", {}
            self.grid, self.empty = grid, colors
        colors = cell_colors(image, self.grid)
        filled = np.max(abs(colors - self.empty), axis=1) > 38
        if self.ours is None and self.request is not None:
            column, level = self.request
            if not filled[column * 6 + level]:
                return "skip", {}
            self.ours = colors[column * 6 + level].copy()
        mine = other = 0
        if np.any(filled):
            if self.ours is None:
                return "skip", {}
            matches = np.max(abs(colors - self.ours), axis=1) < 44
            for cell in np.flatnonzero(filled):
                column, level = divmod(int(cell), 6)
                bit = 1 << (column * 7 + level)
                if level and not (mine | other) & (bit >> 1):
                    return "skip", {}
                if matches[cell]:
                    mine |= bit
                elif (
                    self.theirs is None or np.max(abs(colors[cell] - self.theirs)) < 44
                ):
                    other |= bit
                else:
                    return "skip", {}
        previous_mine, previous_other = self.confirmed
        if previous_mine & ~mine or previous_other & ~other:
            return "skip", {}
        if mine.bit_count() != other.bit_count() or won(mine) or won(other):
            return "skip", {}
        if self.request is not None:
            column, level = self.request
            if (
                not mine & (1 << (column * 7 + level))
                or (other ^ previous_other).bit_count() != 1
            ):
                return "skip", {}
        if other and self.theirs is None:
            first = (other & -other).bit_length() - 1
            self.theirs = colors[(first // 7) * 6 + first % 7].copy()
        column = choose_column(mine, other)
        if column is None:
            return "skip", {}
        self.confirmed = mine, other
        self.request = column, ((mine | other) & COLUMNS[column]).bit_count()
        xs, ys = self.grid
        return "click", {
            "x": round(xs[column] * obs.info["width"] / image.width),
            "y": round(ys[-1] * obs.info["height"] / image.height),
        }
