"""Read an eight-square-wide disc board and reconcile each turn from its picture."""
from functools import lru_cache
import re

import numpy as np


NODE_BUDGET = 450_000

FULL = (1 << 64) - 1
FILE_A = 0x0101010101010101
FILE_H = FILE_A << 7
DIRECTIONS = ((1, FULL ^ FILE_H), (-1, FULL ^ FILE_A), (8, FULL), (-8, FULL),
              (9, FULL ^ FILE_H), (7, FULL ^ FILE_A), (-7, FULL ^ FILE_H), (-9, FULL ^ FILE_A))
CORNERS = sum(1 << i for i in (0, 7, 56, 63))
EDGES = FILE_A | FILE_H | 0xff | (0xff << 56)
CORNER_NEIGHBORS = ((0, (1, 8, 9)), (7, (6, 14, 15)), (56, (48, 49, 57)), (63, (54, 55, 62)))
DIAGONAL = (1 << 27) | (1 << 36)
OTHER_DIAGONAL = (1 << 28) | (1 << 35)


@lru_cache(maxsize=64)
def disc_side(controls, goal):
    controls = ' '.join(controls.lower().split())
    goal = ' '.join(goal.lower().split())
    brief = controls.rstrip('.!?') + '. ' + goal
    if not (re.search(r'\b(?:click|clicking|tap|tapping)\b', controls)
            and re.search(r'\b(?:square|cell)s?\b', controls)
            and re.search(r'\bdis[ck]s?\b', brief)
            and re.search(r'\b(?:bracket|surround|enclose|outflank)\w*', goal)
            and re.search(r'\b(?:flip|capture|turn)\w*', goal)
            and re.search(r'\b(?:most|more)\b', goal)):
        return None
    if re.search(r'\b(?:black|white)\s*(?:and|or|/)\s*(?:white|black)\b', brief):
        return None
    roles = re.findall(r'(?:\byou (?:play(?: as)?|are)|\byour (?:dis[ck]s|pieces) are|'
                       r'(?:^|[.!?] )as) (black|white)\b', brief)
    if len(set(roles)) != 1:
        return None
    side = roles[0]
    opponent = re.findall(r'\b(?:computer|opponent) (?:plays?(?: as)?|is) (black|white)\b', brief)
    placed = re.findall(r'\bplace (?:a |an |your )?(black|white) dis[ck]\b', controls)
    if side in opponent or any(color != side for color in placed):
        return None
    return side


def shift(bits, direction, mask):
    bits &= mask
    return ((bits << direction) & FULL) if direction > 0 else bits >> -direction


def legal(own, other):
    targets = 0
    for direction, mask in DIRECTIONS:
        frontier = shift(own, direction, mask) & other
        while frontier:
            frontier = shift(frontier, direction, mask)
            targets |= frontier
            frontier &= other
    return targets & ~(own | other) & FULL


def place(own, other, target):
    if not target or target & (target - 1) or target & (own | other):
        return None
    flipped = 0
    for direction, mask in DIRECTIONS:
        next_square = shift(target, direction, mask)
        run = 0
        while next_square & other:
            run |= next_square
            next_square = shift(next_square, direction, mask)
        if next_square & own:
            flipped |= run
    return (own | target | flipped, other ^ flipped) if flipped else None


def bits(value):
    while value:
        lowest = value & -value
        yield lowest
        value ^= lowest


def ordered(targets):
    for zone in (CORNERS, EDGES & ~CORNERS, FULL ^ EDGES):
        yield from bits(targets & zone)


def position_score(own, other, mobility):
    def net(mask):
        return (own & mask).bit_count() - (other & mask).bit_count()
    danger = sum(1 << i for c, adjacent in CORNER_NEIGHBORS if not (own | other) & (1 << c)
                 for i in adjacent)
    weight = 3 if (own | other).bit_count() >= 52 else 0
    return (85 * net(CORNERS) - 17 * net(danger) + 5 * net(EDGES) + weight * net(FULL)
            + 6 * (mobility.bit_count() - legal(other, own).bit_count()))


def search(own, other, depth, alpha, beta, passed=False):
    options = legal(own, other)
    if not options:
        if passed or (own | other) == FULL:
            return 1000 * (own.bit_count() - other.bit_count())
        return -search(other, own, depth, -beta, -alpha, True)
    if depth == 0:
        return position_score(own, other, options)
    value = -100000
    for move in ordered(options):
        mine, theirs = place(own, other, move)
        value = max(value, -search(theirs, mine, depth - 1, -beta, -alpha))
        alpha = max(value, alpha)
        if alpha >= beta:
            break
    return value


def choose(own, other):
    native = native_chooser()
    if native is not None:
        import ctypes
        depth, nodes = ctypes.c_int(), ctypes.c_uint()
        candidate = native(own, other, NODE_BUDGET, ctypes.byref(depth), ctypes.byref(nodes))
        if candidate and not candidate & (candidate - 1) and candidate & legal(own, other):
            return candidate
    empty = 64 - (own | other).bit_count()
    depth = empty if empty <= 6 else 3
    score, best = -100001, 0
    for move in ordered(legal(own, other)):
        mine, theirs = place(own, other, move)
        value = -search(theirs, mine, depth - 1, -100001, -score)
        if value > score:
            score, best = value, move
    return best


@lru_cache(maxsize=1)
def native_chooser():
    import ctypes
    from pathlib import Path
    try:
        function = ctypes.CDLL(str(Path(__file__).with_name('disc_search_v1.so'))).sdcp_disc_choice_v1
    except (OSError, AttributeError):
        return None
    function.argtypes = (ctypes.c_uint64, ctypes.c_uint64, ctypes.c_uint,
                         ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_uint))
    function.restype = ctypes.c_uint64
    return function


def intervals(mask, axis):
    density = mask.sum(axis=axis)
    positions = np.flatnonzero(density >= max(32, 0.29 * density.max()))
    runs = np.split(positions, np.flatnonzero(np.diff(positions) > max(4, len(density) // 125)) + 1)
    return [(int(run[0]), int(run[-1]) + 1) for run in runs if len(run) and run[-1] - run[0] >= 80]


def read_cells(rgb, box):
    x, y, w, h = box
    # Check that the same playing surface surrounds all 64 centers.
    def samples(offsets):
        return np.stack([rgb[(y + (np.arange(8) + .5 + dy) * h / 8).astype(int)[:, None],
                             (x + (np.arange(8) + .5 + dx) * w / 8).astype(int)[None, :]]
                         for dx, dy in offsets])
    background = samples([(-.36, -.36), (-.36, .36), (.36, -.36), (.36, .36)])
    surface = np.median(background.reshape(-1, 3), axis=0)
    on_field = (np.abs(background - surface).max(axis=-1) < 65).sum(axis=0)
    if surface.max() - surface.min() < 32 or (on_field < 3).any():
        return None
    centers = samples([(-.13, 0), (.13, 0), (0, -.13), (0, .13),
                       (-.1, -.1), (-.1, .1), (.1, -.1), (.1, .1)])
    hi, lo = centers.max(axis=-1), centers.min(axis=-1)
    dark = ((hi < 105) & (hi - lo < 54)).sum(axis=0)
    light = ((lo > 152) & (hi - lo < 64)).sum(axis=0)
    blank = (np.abs(centers - surface).max(axis=-1) < 58).sum(axis=0)
    known = (dark >= 6).astype(int) + (light >= 6) + (blank >= 6)
    if np.any(known == 0):
        inside = samples([(-.06, 0), (.06, 0), (0, -.06), (0, .06),
                          (-.06, -.06), (-.06, .06), (.06, -.06), (.06, .06)])
        inner_hi, inner_lo = inside.max(axis=-1), inside.min(axis=-1)
        inner_dark = ((inner_hi < 105) & (inner_hi - inner_lo < 54)).sum(axis=0)
        inner_light = ((inner_lo > 152) & (inner_hi - inner_lo < 64)).sum(axis=0)
        # A small disc still needs evidence on both rings. Preserve ambiguous colors.
        dark = np.where((known == 0) & (dark >= 4) & (light == 0) & (inner_dark >= 7), 8, dark)
        light = np.where((known == 0) & (light >= 4) & (dark == 0) & (inner_light >= 7), 8, light)
        known = (dark >= 6).astype(int) + (light >= 6) + (blank >= 6)
    if not np.all(known == 1):
        return None
    return tuple(sum(1 << int(i) for i in np.flatnonzero(count >= 6)) for count in (dark, light))


def rgb_spread(rgb):
    red, green, blue = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    high = np.maximum(np.maximum(red, green), blue)
    low = np.minimum(np.minimum(red, green), blue)
    return high - low


def read_board(image, previous=None):
    rgb = np.asarray(image.convert('RGB'), dtype=np.int16)
    if previous is not None:
        board = read_cells(rgb, previous)
        if board is not None:
            return board, previous
    chroma = rgb_spread(rgb) > 40
    found = []
    for x, right in intervals(chroma, 0):
        for y, bottom in intervals(chroma, 1):
            width, height = right - x, bottom - y
            if not .94 <= width / height <= 1.06:
                continue
            box = x, y, width, height
            board = read_cells(rgb, box)
            if board is not None:
                found.append((board, box))
                continue
            # A colored control adjoining the field can extend one projection.
            # Try each edge of the shorter square and require a unique cell reading.
            side = min(width, height)
            for left, top in sorted({(x, y), (right - side, bottom - side)}):
                square = left, top, side, side
                board = read_cells(rgb, square)
                if board is not None:
                    found.append((board, square))
    return found[0] if len(found) == 1 else None


def our_turn_after(mine, theirs, seen):
    """Follow only opponent additions actually present in the new picture."""
    if (mine | theirs) & ~(seen[0] | seen[1]):
        return False
    replies = legal(theirs, mine)
    if not replies:
        return (mine, theirs) == seen and bool(legal(mine, theirs))
    additions = (seen[0] | seen[1]) & ~(mine | theirs)
    # Limit branching on damaged pictures with runs of apparent forced passes.
    if additions.bit_count() > 4:
        return False
    for reply in bits(replies & additions):
        new_theirs, new_mine = place(theirs, mine, reply)
        if legal(new_mine, new_theirs):
            if (new_mine, new_theirs) == seen:
                return True
        elif our_turn_after(new_mine, new_theirs, seen):
            return True
    return False


class DiscPlayer:
    def __init__(self, side):
        self.side = side
        self.picture = self.reading = self.expected = None

    def decide(self, obs, thumbnail):
        if self.picture == obs.image:
            return 'skip', {}
        self.picture = obs.image
        width, height = obs.info['width'], obs.info['height']
        image = thumbnail(obs.image, min(512, width))
        previous = self.reading[1] if self.reading and image.size == self.size else None
        self.reading = read_board(image, previous)
        self.size = image.size
        if self.reading is None:
            return 'skip', {}
        (black, white), (x, y, w, h) = self.reading
        mine, theirs = (black, white) if self.side == 'black' else (white, black)
        seen = mine, theirs
        if self.expected is None:
            openings = ((DIAGONAL, OTHER_DIAGONAL), (OTHER_DIAGONAL, DIAGONAL))
            if self.side == 'white' and seen in openings:
                self.expected = seen
                return 'skip', {}
            if self.side == 'black':
                ready = seen in openings
            else:
                ready = any(our_turn_after(*opening, seen) for opening in openings)
        else:
            ready = our_turn_after(*self.expected, seen)
        if not ready:
            return 'skip', {}
        move = choose(mine, theirs)
        if not move:
            return 'skip', {}
        self.expected = place(mine, theirs, move)
        row, col = divmod(move.bit_length() - 1, 8)
        return 'click', dict(x=round((x + (col + .5) * w / 8) * width / image.width),
                             y=round((y + (row + .5) * h / 8) * height / image.height))
