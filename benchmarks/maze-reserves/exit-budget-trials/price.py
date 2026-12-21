"""Recompute the pictured fork using the frozen participant's own walking and catch model."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import agent

row = json.load(sys.stdin)
cells = row["maze_tiles"]
charge = row["hud"]["battery"]
player, stairs = cells.index("@"), cells.index(">")
walls = bytes(cell == "#" for cell in cells)
batteries = tuple(i for i, cell in enumerate(cells) if cell == "b")
flowers = [i for i, cell in enumerate(cells) if cell == "f"]
terrain = tuple(2 if i == stairs else int(cell == "#") for i, cell in enumerate(cells))
walks, forecast = agent.flower_intercept_board(terrain)
options = {}
for dest, key in walks[player]:
    if cells[dest] != ".":
        continue
    options[key] = {
        "exit_charge": agent._waypoint_charge(
            walls, batteries, dest, stairs, charge - 1
        )[0],
        "catch_forecast": round(
            max(forecast(dest, f, min(5, charge)) for f in flowers), 6
        ),
    }
print(json.dumps(options))
