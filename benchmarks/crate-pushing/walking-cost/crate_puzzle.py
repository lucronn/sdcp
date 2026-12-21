"""Plan legal pushes on a photographed, square-tiled crate puzzle."""

from collections import Counter, deque
from dataclasses import dataclass
from functools import lru_cache
from heapq import heappop, heappush
from io import BytesIO
from itertools import count
import re

from PIL import Image

try:
    import numpy as np
except ModuleNotFoundError:
    np = None


def crate_rule(controls, goal):
    controls, goal = controls.lower(), goal.lower()
    return (
        np is not None
        and re.search(r"\bpush\w*\b", goal)
        and re.search(r"\b(?:crates?|boxes|box)\b", goal)
        and re.search(r"\b(?:goals?|targets?|marked squares?)\b", goal)
        and re.search(r"\b(?:walk|move|arrow|wasd)\b", controls)
    )


@dataclass(frozen=True)
class Board:
    stride: int
    floor: frozenset
    goals: frozenset
    boxes: frozenset
    player: int

    @property
    def directions(self):
        return (1, self.stride, -1, -self.stride)


def wall_centers(mask):
    """Find regular wall faces, allowing whole rows or columns without a face."""
    scan = mask[::4]
    pad = np.pad(scan, ((0, 0), (1, 1)), constant_values=False)
    _, starts = np.nonzero(~pad[:, :-1] & pad[:, 1:])
    _, ends = np.nonzero(pad[:, :-1] & ~pad[:, 1:])
    widths = ends - starts
    useful = widths[(widths >= 7) & (widths <= 180)]
    if not useful.size:
        return None
    typical = Counter(useful.tolist()).most_common(1)[0][0]
    votes = Counter(((starts + ends - 1)[abs(widths - typical) <= 1] // 2).tolist())
    centers = []
    for center in sorted(c for c, n in votes.items() if n >= max(2, typical // 8)):
        if not centers or center - centers[-1] > 2:
            centers.append(center)
        elif votes[center] > votes[centers[-1]]:
            centers[-1] = center
    if len(centers) < 3:
        return None
    gaps = [b - a for a, b in zip(centers, centers[1:])]
    steps = [gap for gap in gaps if typical <= gap <= 2 * typical]
    if not steps:
        return None
    pitch = float(np.median(steps))
    indices = [round((c - centers[0]) / pitch) for c in centers]
    if not 2 <= indices[-1] <= 30:
        return None
    pitch = (centers[-1] - centers[0]) / indices[-1]
    if any(abs(c - (centers[0] + i * pitch)) > 1.6 for c, i in zip(centers, indices)):
        return None
    return tuple(round(centers[0] + i * pitch) for i in range(indices[-1] + 1)), pitch


def geometry(pixels):
    r, g, b = pixels.transpose(2, 0, 1)
    gray = (r > 105) & (r < 166) & (abs(r - g) < 7) & (abs(g - b) < 7)
    x, y = wall_centers(gray), wall_centers(gray.T)
    if x and y and abs(x[1] - y[1]) <= 1.8:
        return x[0], y[0], round(min(x[1], y[1]) * 0.12)
    return None


def read_board(jpeg, axes=None):
    with Image.open(BytesIO(jpeg)) as im:
        w, h = im.size
        im.draft("RGB", (max(1, w // 2), max(1, h // 2)))
        pixels = np.asarray(im.convert("RGB")).astype(np.int16)
    if axes is None:
        axes = geometry(pixels)
    if not axes:
        return None, None
    xs, ys, offset = axes
    if (
        not offset
        or xs[0] < offset
        or ys[0] < offset
        or xs[-1] + offset >= pixels.shape[1]
        or ys[-1] + offset >= pixels.shape[0]
    ):
        return None, None
    y, x = np.ix_(ys, xs)
    colors = np.median(
        np.stack(
            [
                pixels[y, x + offset],
                pixels[y, x - offset],
                pixels[y + offset, x],
                pixels[y - offset, x],
            ]
        ),
        axis=0,
    )
    r, g, b = colors.transpose(2, 0, 1)
    person = (b > g + 30) & (g > r + 25)
    box = (r > 160) & (g > 100) & (r > g + 15) & (g > b + 65)
    parked = (g > r + 52) & (g > b + 50)
    goal = (r > 150) & (r > g + 32) & (b > 65) & (g > b + 3) & ~box
    floor = (r > 155) & (g > 150) & (abs(r - g) < 28) & (g > b + 15) & (b > 105)
    stride = len(xs) + 2

    def cells(mask):
        return frozenset(
            (int(row) + 1) * stride + int(col) + 1
            for row, col in zip(*np.nonzero(mask))
        )

    people = cells(person)
    boxes = cells(box | parked)
    targets = cells(goal | parked)
    if (
        len(people) != 1
        or not 1 <= len(boxes) <= 12
        or not len(boxes) - 1 <= len(targets) <= len(boxes)
    ):
        return None, None
    player = next(iter(people))
    open_tiles = cells(floor | person | goal | box | parked)
    # The background may have the same colour as the floor outside the walls.
    room = frozenset(walk(open_tiles, frozenset(), player, (1, stride, -1, -stride)))
    if not (boxes | targets) <= room:
        return None, None
    return Board(stride, room, targets, boxes, player), axes


def walk(floor, boxes, start, directions, *, distances=False):
    """Map reachable squares to their first step, or their shortest distance."""
    paths = {start: 0}
    pending = deque([start])
    while pending:
        cell = pending.popleft()
        for delta in directions:
            neighbor = cell + delta
            if neighbor in floor and neighbor not in boxes and neighbor not in paths:
                paths[neighbor] = paths[cell] + 1 if distances else paths[cell] or delta
                pending.append(neighbor)
    return paths


def shorter_walks(board, route):
    """Interleave different crates' push paths when a complete legal order saves walking."""
    if (
        not 2 <= len(board.boxes) <= 8
        or not 2 <= len(route) <= 40
        or len(board.floor) > 110
    ):
        return route
    starts = sorted(board.boxes)
    owners = {cell: i for i, cell in enumerate(starts)}
    chains = [[] for cell in starts]

    @lru_cache(maxsize=256)
    def distances(boxes, player):
        return walk(board.floor, boxes, player, board.directions, distances=True)

    baseline = 0
    player = board.player
    for box, delta in route:
        behind, target = box - delta, box + delta
        available = distances(frozenset(owners), player)
        if (
            box not in owners
            or behind not in available
            or target not in board.floor
            or target in owners
        ):
            return route
        identity = owners.pop(box)
        chains[identity].append((box, delta))
        owners[target] = identity
        baseline += available[behind]
        player = box
    if baseline == 0 or frozenset(owners) != board.goals:
        return route

    # Consuming the next push in a chain fixes that crate's new position.
    positions = [
        [start] + [box + d for box, d in chain] for start, chain in zip(starts, chains)
    ]
    frontier = {((0,) * len(chains), board.player): (0, ())}
    for _ in route:
        following = {}
        for (counts, player), (cost, prefix) in frontier.items():
            boxes = frozenset(path[n] for n, path in zip(counts, positions))
            available = distances(boxes, player)
            for i, n in enumerate(counts):
                if n == len(chains[i]):
                    continue
                box, delta = chains[i][n]
                behind = box - delta
                if behind not in available or box + delta in boxes:
                    continue
                total = cost + available[behind]
                state = counts[:i] + (n + 1,) + counts[i + 1 :], box
                if total < baseline and (
                    state not in following or total < following[state][0]
                ):
                    following[state] = total, prefix + ((box, delta),)
        if not following:
            return route
        # Bound planning in one contest reply. The pictured solver's original
        # solution remains available even if all the shortened prefixes fail.
        frontier = dict(sorted(following.items(), key=lambda item: item[1][0])[:16])
    return list(min(frontier.values(), key=lambda value: value[0])[1])


class PushSearch:
    """Incrementally search crate pushes. Walking within a reachable region is interchangeable."""

    def __init__(self, board):
        self.board = board
        self.floor, self.goals, self.deltas = board.floor, board.goals, board.directions
        distances = []
        for goal in sorted(self.goals):
            distance = {goal: 0}
            queue = deque([goal])
            while queue:
                cell = queue.popleft()
                for d in self.deltas:
                    prev = cell - d
                    if (
                        prev in self.floor
                        and prev - d in self.floor
                        and prev not in distance
                    ):
                        distance[prev] = distance[cell] + 1
                        queue.append(prev)
            distances.append(distance)
        self.viable = set().union(*distances)
        self.costs = {
            cell: tuple(m.get(cell, 10000) for m in distances) for cell in self.viable
        }

        @lru_cache(maxsize=24000)
        def assign(boxes, goals):
            if not boxes:
                return 0
            costs = self.costs[boxes[0]]
            return min(
                (
                    dist + assign(boxes[1:], goals ^ (1 << i))
                    for i, dist in enumerate(costs)
                    if goals & (1 << i) and dist < 10000
                ),
                default=10000,
            )

        self.assign = assign
        self.origin = board.player, board.boxes
        self.ids = count()
        self.pending = []
        self.visited = {}
        self.parent = {}
        self.add(board.boxes, board.player, 0, None, None)

    def add(self, boxes, player, steps, parent, push):
        if not boxes <= self.viable:
            return
        if len(boxes) <= 8:
            estimate = self.assign(tuple(sorted(boxes)), (1 << len(self.goals)) - 1)
        else:
            distances = [self.costs[b] for b in boxes]
            estimate = max(sum(map(min, distances)), sum(map(min, zip(*distances))))
        if estimate >= 10000:
            return
        available = walk(self.floor, boxes, player, self.deltas)
        key = (boxes, min(available))
        if self.visited.get(key, 100000) <= steps:
            return
        self.visited[key] = steps
        self.parent[key] = (parent, push)
        heappush(
            self.pending,
            (steps + 2 * estimate, estimate, next(self.ids), steps, key, player),
        )

    def advance(self, budget=24):
        expansions = min(budget, max(1, 8000 // (len(self.floor) * len(self.goals))))
        for _ in range(expansions):
            if not self.pending or len(self.visited) > 60000:
                self.pending.clear()
                return None
            _, _, _, steps, key, player = heappop(self.pending)
            if self.visited[key] != steps:
                continue
            boxes = key[0]
            if boxes == self.goals:
                route = []
                while self.parent[key][0] is not None:
                    key, push = self.parent[key]
                    route.append(push)
                return shorter_walks(self.board, list(reversed(route)))
            reachable = walk(self.floor, boxes, player, self.deltas)
            for box in sorted(boxes):
                for d in self.deltas:
                    dest = box + d
                    if (
                        box - d in reachable
                        and dest in self.viable
                        and dest not in boxes
                    ):
                        self.add(boxes - {box} | {dest}, box, steps + 1, key, (box, d))
        return None


class CratePlayer:
    def __init__(self, keys):
        self.keys = keys
        self.last_jpeg = self.picture = None
        self.layout = self.search = self.route = self.expected = None

    def decide(self, obs):
        wait = ("skip", {})
        if obs.image != self.last_jpeg:
            self.picture, _ = read_board(obs.image)
            self.last_jpeg = obs.image
        board = self.picture
        if board is None:
            self.route = self.expected = self.search = None
            return wait
        visible = board.goals
        if self.layout and (board.stride, board.floor) == self.layout[:2]:
            previous = self.layout[2]
            if visible <= previous and previous - visible <= {board.player}:
                visible = previous
        if len(visible) != len(board.boxes):
            self.route = self.expected = self.search = None
            return wait
        layout = (board.stride, board.floor, visible)
        state = board.player, board.boxes
        if self.layout != layout:
            self.route = self.expected = self.search = None
            self.layout = layout
        if self.expected:
            frame, wanted, was_push = self.expected
            receipt = obs.last_action or {}
            ran = receipt.get("run_frame")
            received = receipt.get("received_frame")
            accepted = (
                receipt.get("ok") is True
                and receipt.get("tool") == "press_key"
                and receipt.get("frame") == obs.frame
                and type(ran) is int
                and type(received) is int
                and frame < ran <= received <= obs.frame
                and not any(
                    receipt.get(k) for k in ("error", "dropped", "replaced", "notice")
                )
            )
            if state != wanted or not accepted:
                self.route = self.search = None
            elif was_push:
                self.route.pop(0)
            self.expected = None
        if board.boxes == visible:
            return wait
        if not self.route:
            if self.search is None or self.search.origin != state:
                self.search = PushSearch(
                    Board(board.stride, board.floor, visible, board.boxes, board.player)
                )
            self.route = self.search.advance()
            if not self.route:
                return wait
            self.search = None
        box, delta = self.route[0]
        stand = box - delta
        paths = walk(board.floor, board.boxes, board.player, board.directions)
        if (
            box not in board.boxes
            or stand not in paths
            or box + delta not in board.floor - board.boxes
        ):
            self.route = None
            return wait
        pushing = board.player == stand
        step = delta if pushing else paths[stand]
        boxes = board.boxes - {box} | {box + delta} if pushing else board.boxes
        self.expected = obs.frame, (board.player + step, boxes), pushing
        return "press_key", {"key": self.keys[board.directions.index(step)]}
