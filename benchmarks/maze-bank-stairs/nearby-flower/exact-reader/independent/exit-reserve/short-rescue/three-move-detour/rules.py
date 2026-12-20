"""Frozen stair rules exported by export_rules.py."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from chase_helpers import DUNGEON_WIDTH, dungeon_routes, flower_intercept_board

DUNGEON_KEYS = ('ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight')


def previous_stairs(cells, player, stairs, charge, proposed):
    """Leave with the remaining charge when a detour has no nearby refill."""
    if proposed not in DUNGEON_KEYS or not 2 <= charge <= 24:
        return proposed
    distance = abs(player % DUNGEON_WIDTH - stairs % DUNGEON_WIDTH) + abs(player // DUNGEON_WIDTH - stairs // DUNGEON_WIDTH)
    if distance != 1 or any(cell not in '#.@bf>' for cell in cells):
        return proposed
    offsets = (-DUNGEON_WIDTH, DUNGEON_WIDTH, -1, 1)
    exit_key = DUNGEON_KEYS[offsets.index(stairs - player)]
    if proposed == exit_key:
        return proposed
    ground = list(cells)
    ground[stairs] = '#'
    routes = dungeon_routes(ground, player)
    if any(cell == 'b' and tile in routes and routes[tile][0] < charge
           for tile, cell in enumerate(cells)):
        return proposed
    blocked = tuple(2 if tile == stairs else int(cell == '#') for tile, cell in enumerate(cells))
    walks, success_after = flower_intercept_board(blocked)
    destination = next((tile for tile, key in walks[player] if key == proposed), player)
    if any(cell == 'f' and success_after(destination, tile, 2) > 0 for tile, cell in enumerate(cells)):
        return proposed
    # One step out, one back and one onto the stairs must leave some charge.
    if charge > 3 and cells[destination] == '.':
        for neighbor, _ in walks[destination]:
            if cells[neighbor] == 'f' and success_after(destination, neighbor, 3) > 0:
                return proposed
    return exit_key


def trial_stairs(cells, player, stairs, charge, proposed):
    """Leave with the remaining charge when a detour has no nearby refill."""
    if proposed not in DUNGEON_KEYS or not 2 <= charge <= 24:
        return proposed
    distance = abs(player % DUNGEON_WIDTH - stairs % DUNGEON_WIDTH) + abs(player // DUNGEON_WIDTH - stairs // DUNGEON_WIDTH)
    if distance != 1 or any(cell not in '#.@bf>' for cell in cells):
        return proposed
    offsets = (-DUNGEON_WIDTH, DUNGEON_WIDTH, -1, 1)
    exit_key = DUNGEON_KEYS[offsets.index(stairs - player)]
    if proposed == exit_key:
        return proposed
    ground = list(cells)
    ground[stairs] = '#'
    routes = dungeon_routes(ground, player)
    if any(cell == 'b' and tile in routes and routes[tile][0] < charge
           for tile, cell in enumerate(cells)):
        return proposed
    blocked = tuple(2 if tile == stairs else int(cell == '#') for tile, cell in enumerate(cells))
    walks, success_after = flower_intercept_board(blocked)
    destination = next((tile for tile, key in walks[player] if key == proposed), player)
    if any(cell == 'f' and success_after(destination, tile, 2) > 0 for tile, cell in enumerate(cells)):
        return proposed
    # One step out, one back and one onto the stairs must leave some charge.
    if charge > 3 and cells[destination] == '.':
        for neighbor, _ in walks[destination]:
            if cells[neighbor] == 'f' and success_after(destination, neighbor, 3) > 0:
                return proposed
        # Three moves out, three back and the exit must leave positive charge.
        if charge > 7 and any(cell == 'f' and success_after(destination, tile, 3) > 0
                              for tile, cell in enumerate(cells)):
            return proposed
    return exit_key
