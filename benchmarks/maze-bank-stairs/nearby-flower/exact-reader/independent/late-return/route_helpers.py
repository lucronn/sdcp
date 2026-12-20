"""Verbatim helpers extracted from the frozen notebook by extract_helpers.py."""


from collections import deque
from functools import lru_cache
from types import MappingProxyType


_OPEN = bytes([1]) + bytes(255)


@lru_cache(maxsize=16)
def _edges(width, size):
    rows = (size + width - 1) // width
    first = (b'\0' + b'\1' * (width - 1)) * rows
    last = (b'\1' * (width - 1) + b'\0') * rows
    return int.from_bytes(first[:size], 'little'), int.from_bytes(last[:size], 'little')


@lru_cache(maxsize=16)
def _neighbors(width, blocked):
    """For each source cell store four bits indicating which neighbors are open."""
    size = len(blocked)
    can_left, can_right = _edges(width, size)
    opened = int.from_bytes(blocked.translate(_OPEN), 'little')
    extent = (1 << (8 * size)) - 1
    up = (opened << (8 * width)) & extent
    down = opened >> (8 * width)
    left = (opened << 8) & can_left
    right = (opened >> 8) & can_right
    return (up | down << 1 | left << 2 | right << 3).to_bytes(size, 'little')


@lru_cache(maxsize=16)
def _directions(width, labels):
    ordered = tuple(zip((-width, width, -1, 1), labels))
    return tuple(tuple(step for i, step in enumerate(ordered) if mask & (1 << i)) for mask in range(16))


def _check_grid(width, blocked, start):
    if (type(width) is not int or not 1 <= width <= 4096 or not isinstance(blocked, bytes)
            or not 0 < len(blocked) <= 4096 or type(start) is not int or not 0 <= start < len(blocked)):
        raise ValueError('expected a mask of 1 to 4096 cells and an in-range start')


@lru_cache(maxsize=512)
def first_contacts(width, blocked, start, terminals, labels=('up', 'down', 'left', 'right')):
    """Return shortest routes to the first terminals encountered on each branch.

    Terminals can be entered, but cannot be crossed. Results follow BFS order.
    """
    _check_grid(width, blocked, start)
    if len(labels) != 4 or any(type(cell) is not int or not 0 <= cell < len(blocked)
                               for cell in terminals):
        raise ValueError('expected four labels and in-range terminals')
    wanted = set(terminals)
    found = {}
    if blocked[start] or not wanted:
        return MappingProxyType(found)
    if start in wanted:
        return MappingProxyType({start: (0, None)})
    neighbors = _neighbors(width, blocked)
    directions = _directions(width, labels)
    seen = bytearray(len(blocked))
    seen[start] = 1
    pending = deque([(start, 0, None)])
    while pending and wanted:
        cell, distance, first = pending.popleft()
        for delta, label in directions[neighbors[cell]]:
            dest = cell + delta
            if seen[dest]:
                continue
            seen[dest] = 1
            move = label if distance == 0 else first
            if dest in wanted:
                found[dest] = distance + 1, move
                wanted.remove(dest)
            else:
                pending.append((dest, distance + 1, move))
    return MappingProxyType(found)


@lru_cache(maxsize=128)
def grid_routes(width, blocked, start, labels=('up', 'down', 'left', 'right')):
    """Map each reachable cell to (distance, first direction), in BFS order.

    Any nonzero byte blocks entry. A short final row ends at the last cell.
    The start itself is included at distance zero.
    """
    _check_grid(width, blocked, start)
    if len(labels) != 4:
        raise ValueError('expected four direction labels')
    neighbors = _neighbors(width, blocked)
    directions = _directions(width, labels)
    routes = {start: (0, None)}
    pending = deque([start])
    while pending:
        cell = pending.popleft()
        distance, first = routes[cell]
        for delta, label in directions[neighbors[cell]]:
            other = cell + delta
            if other not in routes:
                routes[other] = distance + 1, label if distance == 0 else first
                pending.append(other)
    return MappingProxyType(routes)


DUNGEON_WIDTH = 30


DUNGEON_KEYS = ('ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight')


DUNGEON_WALLS = bytes(value == ord('#') for value in range(256))


def dungeon_routes(cells, start):
    blocked = ''.join(cells).encode('ascii', 'replace').translate(DUNGEON_WALLS)
    return grid_routes(DUNGEON_WIDTH, blocked, start, DUNGEON_KEYS)


@lru_cache(maxsize=16)
def dungeon_passages(walls):
    directions = ((-DUNGEON_WIDTH, 'ArrowUp'), (DUNGEON_WIDTH, 'ArrowDown'),
                  (-1, 'ArrowLeft'), (1, 'ArrowRight'))
    return tuple(tuple((dest, key) for delta, key in directions
                       if 0 <= (dest := cell + delta) < len(walls) and not walls[dest]
                       and abs(cell % DUNGEON_WIDTH - dest % DUNGEON_WIDTH) <= 1)
                 for cell in range(len(walls)))


@lru_cache(maxsize=96)
def _cell_charge_plan(walls, batteries, player, stairs, charge):
    """Resolve ambiguous first moves in the original cell-by-cell search order."""
    passages = dungeon_passages(walls)
    bits = {cell: 1 << i for i, cell in enumerate(batteries)}
    queue = deque([(player, 0, charge, None)])
    reached = {(player, 0): charge}
    best_exit = -1
    first_step = recharge_step = None
    while queue:
        cell, used, remaining, first = queue.popleft()
        if remaining < reached[cell, used]:
            continue
        for dest, key in passages[cell]:
            bit = bits.get(dest, 0)
            pickup = bit and not used & bit
            energy = min(49, remaining + 5) if pickup else remaining - 1
            move = first or key
            if dest == stairs:
                if energy > best_exit:
                    best_exit, first_step = energy, move
                continue
            state = (dest, used | bit)
            if energy <= 0 or energy <= reached.get(state, -1):
                continue
            if pickup and recharge_step is None:
                recharge_step = move
            reached[state] = energy
            queue.append((*state, energy, move))
    return best_exit, first_step, recharge_step


@lru_cache(maxsize=2048)
def _waypoint_charge(walls, batteries, player, stairs, charge):
    """Rank paths by exit charge, then length, stopping at every unspent battery."""
    routes = first_contacts(DUNGEON_WIDTH, walls, player, batteries + (stairs,), DUNGEON_KEYS)
    best, length, first, ambiguous, recharge = -1, 0, None, False, None
    for dest, (distance, move) in routes.items():
        if distance > charge:
            continue
        energy = charge - distance
        steps = distance
        if dest != stairs:
            if recharge is None:
                recharge = move
            remaining = tuple(cell for cell in batteries if cell != dest)
            energy, rest, _, _, _ = _waypoint_charge(
                walls, remaining, dest, stairs, min(49, energy + 6))
            if energy < 0:
                continue
            steps += rest
        if energy > best or (energy == best and steps < length):
            best, length, first, ambiguous = energy, steps, move, False
        elif energy == best and steps == length and move != first:
            ambiguous = True
    return best, length, first, ambiguous, recharge


@lru_cache(maxsize=96)
def dungeon_charge_plan(walls, batteries, player, stairs, charge):
    """Return the exit charge, canonical first arrow, and nearest affordable pickup arrow."""
    if (not 0 < charge <= 50 or len(batteries) > 5 or len(set(batteries)) != len(batteries)
            or walls[player] or player == stairs or player in batteries or stairs in batteries):
        return _cell_charge_plan(walls, batteries, player, stairs, charge)
    best, _, first, ambiguous, recharge = _waypoint_charge(bytes(walls), batteries, player, stairs, charge)
    if ambiguous:
        return _cell_charge_plan(walls, batteries, player, stairs, charge)
    return best, first, recharge


DUNGEON_STATIC = str.maketrans('@f', '..')
