"""Independently price candidate and recorded arrows on the public 30 by 20 rooms."""
from collections import deque
from functools import lru_cache

OFFSETS = {"ArrowUp": -30, "ArrowDown": 30, "ArrowLeft": -1, "ArrowRight": 1}


def neighbors(cell):
    for key, step in OFFSETS.items():
        dest = cell + step
        if 0 <= dest < 600 and abs(dest % 30 - cell % 30) <= 1:
            yield key, dest


def best_exit(board, start, stairs, charge, spent=()):
    """Breadth first cell search, retaining the strongest charge seen at each used-battery mask."""
    if charge < 1:
        return -1, 0
    batteries = {pos: 1 << i for i, pos in enumerate(j for j, c in enumerate(board) if c == "b" and j not in spent)}
    paths = {i: tuple(dest for _, dest in neighbors(i) if board[dest] != "#")
             for i, c in enumerate(board) if c != "#"}
    queue = deque([(start, 0, charge, 0)])
    reached = {(start, 0): charge}
    best = (-1, 0)
    while queue:
        cell, mask, level, steps = queue.popleft()
        for dest in paths[cell]:
            bit = batteries.get(dest, 0)
            energy = min(49, level + 5) if bit and not (mask & bit) else level - 1
            if dest == stairs:
                best = max(best, (energy, -steps - 1))
            elif energy > 0:
                state = (dest, mask | bit)
                if energy > reached.get(state, -1):
                    reached[state] = energy
                    queue.append((*state, energy, steps + 1))
    return best[0], -best[1]


def flower_value(board, dest, flower, stairs):
    @lru_cache(None)
    def open_neighbors(tile):
        return [n for _, n in neighbors(tile) if board[n] != "#" and n != stairs]

    @lru_cache(None)
    def after(arrival, plant, turns):
        if arrival == plant:
            return 1.
        if turns == 1:
            return 0.
        options = [n for n in open_neighbors(plant) if n != arrival] or [plant]
        return .93 * sum(before(arrival, n, turns - 1) for n in options) / len(options)

    @lru_cache(None)
    def before(player, plant, turns):
        distance = abs(player % 30 - plant % 30) + abs(player // 30 - plant // 30)
        if distance > 2*turns - 1:
            return 0.
        if distance == 1:
            return 1.
        options = list(open_neighbors(player))
        if any(board[n] == "#" for _, n in neighbors(player)):
            options.append(player)
        return max((after(n, plant, turns) for n in options), default=0.)

    return after(dest, flower, 3)


def alternatives(board, hud, key):
    player, stairs = board.index("@"), board.index(">")
    moves = dict(neighbors(player))
    orig = moves.get(key)
    if orig is None or board[orig] != "." or not 1 <= hud["battery"] <= 44:
        return []
    options = [(move, dest) for move, dest in moves.items() if board[dest] == "b"]
    if not options or board.count("b") > 5:
        return []
    flowers = [i for i, c in enumerate(board) if c == "f"
               and abs(i % 30 - player % 30) + abs(i // 30 - player // 30) <= 5]
    def price(move, dest, level, spent):
        exit_charge, length = best_exit(board, dest, stairs, level, spent)
        return dict(key=move, dest=dest, exit_charge=exit_charge, remaining_steps=length,
                    flowers=[flower_value(board, dest, f, stairs) for f in flowers])
    return [price(key, orig, hud["battery"] - 1, ())] + [
        price(move, dest, hud["battery"] + 5, (dest,)) for move, dest in options]


def choice(options):
    original = options[0]
    def score(x):
        return x["exit_charge"], -x["remaining_steps"]
    best = original
    for item in options[1:]:
        if item["exit_charge"] >= 0 and score(item) > score(best) and all(
                a >= b for a, b in zip(item["flowers"], original["flowers"], strict=True)):
            best = item
    return best
