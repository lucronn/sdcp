"""Frozen maze helpers used in the archived chase comparison."""
from functools import lru_cache
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "late-return"))
from route_helpers import DUNGEON_WIDTH, dungeon_charge_plan, dungeon_passages, dungeon_routes


@lru_cache(maxsize=8)
def flower_intercept_board(blocked):
    """Cache legal walking and flower transitions for this visible room."""
    steps = dungeon_passages(blocked)
    walks = []
    drifts = []
    for cell, neighbors in enumerate(steps):
        options = list(neighbors)
        used = {key for _, key in neighbors}
        for delta, key in ((-DUNGEON_WIDTH, 'ArrowUp'), (DUNGEON_WIDTH, 'ArrowDown'),
                           (-1, 'ArrowLeft'), (1, 'ArrowRight')):
            wall = cell + delta
            if (key not in used and 0 <= wall < len(blocked)
                    and abs(wall % DUNGEON_WIDTH - cell % DUNGEON_WIDTH) <= 1 and blocked[wall] == 1):
                options.append((cell, key))
                break
        walks.append(tuple(options))
        drifts.append(tuple(tile for tile, _ in neighbors))

    def success_after(destination, flower, remaining):
        if destination == flower:
            return 1.0
        if remaining == 1:
            return 0.0
        possible = [tile for tile in drifts[flower] if tile != destination]
        if not possible:
            possible = [flower]
        return .93 * sum(value(destination, tile, remaining - 1) for tile in possible) / len(possible)

    @lru_cache(maxsize=32768)
    def value(player, flower, remaining):
        distance = abs(player % DUNGEON_WIDTH - flower % DUNGEON_WIDTH) + abs(player // DUNGEON_WIDTH - flower // DUNGEON_WIDTH)
        if distance > 2 * remaining - 1:
            return 0.0
        if distance == 1:
            return 1.0
        return max((success_after(dest, flower, remaining) for dest, _ in walks[player]), default=0.0)

    return walks, success_after


def tied_intercept_exit(cells, player, stairs, charge, flower, walks, success_after, chance, first):
    """Among equally likely immediate catches, keep the stronger exit if the pickup happens."""
    neighbors = dungeon_passages(tuple(cell == '#' for cell in cells))
    if any(cells[cell] in ('b', 'f', '>') for cell, _ in neighbors[player]):
        return first
    origin = next((cell for cell, key in walks if key == first), player)
    if cells[origin] != '.':
        return first
    drift = {cell for cell, _ in neighbors[flower] if cell != stairs}

    def catch_cells(position):
        return drift.intersection(cell for cell, _ in neighbors[position] if cell != stairs)

    targets = catch_cells(origin)
    if not targets:
        return first
    alternatives = [cell_key for cell_key in walks if cell_key[0] != origin and cells[cell_key[0]] == '.'
                    and success_after(cell_key[0], flower, charge) == chance and catch_cells(cell_key[0]) == targets]
    if not alternatives:
        return first
    walls = tuple(cell == '#' for cell in cells)
    batteries = tuple(i for i, cell in enumerate(cells) if cell == 'b')
    # The approach consumes one charge. A successful adjacent catch adds ten.
    after_pickup = charge - 1 + 10
    best, _, _ = dungeon_charge_plan(walls, batteries, origin, stairs, after_pickup)
    for destination, key in alternatives:
        reserve, _, _ = dungeon_charge_plan(walls, batteries, destination, stairs, after_pickup)
        if reserve > max(0, best):
            best, first = reserve, key
    return first


def rescue_flower(cells, player, stairs, charge, headings, *, minimum_chance=0., price_after_pickup=False):
    """Choose a move that can intercept a visible flower within the remaining charge."""
    ground = list(cells)
    ground[stairs] = '#'
    paths = dungeon_routes(ground, player)
    flowers = [(distance, cell) for cell, (distance, _) in paths.items()
               if cells[cell] == 'f' and distance <= 2 * charge - 1]
    if not flowers:
        return None
    distance, nearest = min(flowers)
    if distance == 1:
        return paths[nearest][1]
    horizon = min(5, charge)
    local = [cell for distance, cell in flowers if distance <= 2 * horizon - 1]
    fallback = paths[nearest][1]
    if not local:
        return None if minimum_chance else fallback
    # The stairs block the local model but entering them is not a wall bump.
    walls = tuple(2 if index == stairs else int(cell == '#') for index, cell in enumerate(cells))
    walks, success_after = flower_intercept_board(walls)
    best_value, best_move = 0.0, fallback
    for destination, key in walks[player]:
        chance = max(success_after(destination, flower, horizon) for flower in local)
        if chance > best_value or (chance == best_value and key == fallback):
            best_value, best_move = chance, key
    if best_value < minimum_chance:
        return None
    if price_after_pickup and 2 <= charge <= 3 and len(local) == 1 and best_value > 0:
        return tied_intercept_exit(cells, player, stairs, charge, local[0], walks[player],
                                   success_after, best_value, best_move)
    return best_move


def flower_on_battery_route(cells, batteries, player, destination, stairs, charge):
    """Check whether this approach to a flower also shortens an affordable walk to a battery."""
    if not batteries or cells[destination] != '.' or any(c not in '#.@bf>' for c in cells):
        return False
    ground = list(cells)
    ground[stairs] = '#'
    routes = dungeon_routes(ground, player)
    affordable = {b: routes[b][0] for b in batteries if b in routes and routes[b][0] < charge}
    if not affordable:
        return False
    horizon = min(5, charge)
    drift_walls = tuple(2 if i == stairs else int(c == '#') for i, c in enumerate(cells))
    _, success_after = flower_intercept_board(drift_walls)
    for flower, (distance, _) in routes.items():
        if cells[flower] != 'f' or distance > 2 * horizon - 1:
            continue
        from_flower = dungeon_routes(ground, flower)
        if destination not in from_flower or from_flower[destination][0] + 1 != distance:
            continue
        on_route = any(b in from_flower and distance + from_flower[b][0] == length
                       for b, length in affordable.items())
        if on_route and success_after(destination, flower, horizon) >= .55:
            return True
    return False


def viable_rescue_step(cells, walls, batteries, player, stairs, charge, exit_charge, first, rescue):
    """Keep a usable exit when a speculative flower step spends the last route."""
    if exit_charge < 2 or first is None or rescue == first:
        return rescue
    neighbors = dungeon_passages(walls)[player]
    destination = next((cell for cell, key in neighbors if key == rescue), player)
    if cells[destination] in ('b', 'f', '>'):
        return rescue
    # A wall bump costs a turn at the current cell.
    after, _, _ = dungeon_charge_plan(walls, batteries, destination, stairs, charge - 1)
    if after == 0 and flower_on_battery_route(cells, batteries, player, destination, stairs, charge):
        return rescue
    return first if after <= 0 else rescue
