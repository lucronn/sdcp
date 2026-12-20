"""Short-rescue rule from the frozen contestant; see export_rule.py."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from chase_helpers import (dungeon_charge_plan, dungeon_passages, flower_intercept_board,
                           flower_on_battery_route, rescue_flower)


def viable_rescue_step(cells, walls, batteries, player, stairs, charge, exit_charge, first, rescue, *, catch_horizon=0):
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
    if (after <= 0 and catch_horizon and 2 <= charge <= 24 and exit_charge <= 14
            and not any(cells[tile] in 'bf>' for tile, _ in neighbors)
            and len(cells) == 600 and cells.count('@') == cells.count('>') == 1
            and all(tile in '#.@bf>' for tile in cells)):
        blocked = tuple(2 if index == stairs else int(tile == '#') for index, tile in enumerate(cells))
        _, catch_after = flower_intercept_board(blocked)
        for flower, tile in enumerate(cells):
            if tile == 'f' and (catch_after(destination, flower, 2) > 0
                    or (catch_horizon == 3 and catch_after(destination, flower, 3) > 0)):
                return rescue
    return first if after <= 0 else rescue
