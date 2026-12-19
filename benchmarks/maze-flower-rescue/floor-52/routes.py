"""Measure the route to each pictured pickup and the charge left at the stairs."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
sys.path.insert(0, str(STUDY))
from check import ARROWS, moves, read_picture, stationary_route
from live import accepted, read_game


def neighbors(cell):
    for key, step in ARROWS.items():
        other = cell + step
        if 0 <= other < 600 and abs(other % 30 - cell % 30) <= 1:
            yield key, other


def distances(terrain, start):
    distance = {start: 0}
    pending = deque([start])
    while pending:
        cell = pending.popleft()
        for _, other in neighbors(cell):
            if other not in distance and terrain[other] != "#":
                distance[other] = distance[cell] + 1
                pending.append(other)
    return distance


def ground(board):
    return board.translate(str.maketrans({"@": ".", "f": "."}))


def place(terrain, cell):
    assert terrain[cell] == "."
    return terrain[:cell] + "@" + terrain[cell + 1:]


def photo(path, row):
    assert sha256(path.read_bytes()).hexdigest() == row["image_sha256"]
    board, hud = read_picture(path)
    assert board == row["maze_tiles"] and hud == row["hud"]
    return board


def approach(rows):
    start = rows[7336]
    opening = photo(HERE / "floor-50-turn.jpg", start)
    terrain = ground(opening)
    origin = opening.index("@")
    charge = start["hud"]["battery"]
    flowers = [cell for cell, tile in enumerate(opening) if tile == "f"]
    options = moves(place(terrain, origin), charge)
    choices = {}
    for key, dest in neighbors(origin):
        if terrain[dest] == ".":
            d = distances(terrain, dest)
            choices[key] = dict(distance_to_flowers={str(c): d[c] for c in flowers},
                                exit_charge=options[key])
    assert choices["ArrowRight"]["distance_to_flowers"] == choices["ArrowDown"]["distance_to_flowers"]
    assert min(choices["ArrowRight"]["distance_to_flowers"].values()) == 4
    assert start["params"]["key"] == "ArrowDown"
    assert all(accepted(rows[f], rows[f - 4]) for f in range(7340, 7460, 4))
    reward = next(rows[f] for f in range(7340, 7460, 4) if rows[f]["hud"]["nutrients"] > start["hud"]["nutrients"])
    turns = [r for f,r in rows.items() if start["frame"] <= f < reward["frame"] and r["tool"] == "press_key"]
    assert len(turns) == 8
    assert all(ground(r["maze_tiles"]) == terrain for r in turns)
    caught = turns[-1]
    original_side = caught["maze_tiles"].index("@")
    tile = original_side + ARROWS[caught["params"]["key"]]
    assert caught["maze_tiles"][tile] == "f" and reward["maze_tiles"].index("@") == original_side
    assert reward["hud"]["battery"] == caught["hud"]["battery"] + 10
    assert reward["hud"]["nutrients"] == caught["hud"]["nutrients"] + 1
    paths = {origin: []}
    for turn, following in zip(turns, turns[1:]):
        next_paths = {}
        for cell, path in paths.items():
            for key, dest in neighbors(cell):
                if (terrain[dest] == "." and turn["maze_tiles"][dest] != "f"
                        and following["maze_tiles"][dest] != "f"):
                    next_paths.setdefault(dest, path + [dest])
        paths = next_paths
    sides = []
    for key, other in neighbors(tile):
        if other not in paths:
            continue
        after = max(moves(place(terrain, other), reward["hud"]["battery"]).values())
        sides.append(dict(cell=other, walk=paths[other], exit_charge=after))
    original = next(s for s in sides if s["cell"] == original_side)
    best = max(sides, key=lambda s: s["exit_charge"])
    actual_walk = [r["maze_tiles"].index("@") for r in turns[1:]]
    entry = next(rows[f] for f in range(reward["frame"], 7500, 4) if rows[f]["hud"]["floor"] == 51)
    assert original["exit_charge"] == entry["hud"]["battery"] == 5 and best["exit_charge"] == 7
    return dict(frame=start["frame"], photo=start["image_sha256"], player=origin, charge=charge,
                first_move_choices=choices, pickup_frame=caught["frame"], pickup_cell=tile,
                charge_after_pickup=reward["hud"]["battery"], steps_before_pickup=len(turns)-1,
                actual_side=original_side, actual_walk=actual_walk, pictured_next_floor_charge=entry["hud"]["battery"],
                possible_sides_on_recorded_flower_positions=sides)


def floor_budget(rows, best_attempt):
    peak = rows[best_attempt["peak_frame"]]
    reference = photo(STUDY / "july/pictures" / (peak["image_sha256"] + ".jpg"), peak)
    terrain = ground(reference)
    playable = [r for r in rows.values() if r.get("hud") and r["hud"]["floor"] == 52
                and r.get("maze_tiles") and r["frame"] < best_attempt["depleted_frame"]]
    assert all(ground(r["maze_tiles"]) == terrain for r in playable)
    first = playable[0]
    food = next(r for r in playable if r["hud"]["nutrients"] > first["hud"]["nutrients"])
    budgets = []
    for r in (first, food, peak):
        player = r["maze_tiles"].index("@")
        budget = r["hud"]["battery"]
        d = distances(terrain, player)
        closest = min((d[c],c) for c,tile in enumerate(terrain) if tile == "b")
        board = place(terrain, player)
        for needed in range(budget, 51):
            choices = moves(board, needed)
            if max(choices.values()) > 0:
                break
        else:
            raise ValueError("No affordable exit even with full charge")
        key = max(choices, key=choices.get)
        route = stationary_route(board, needed, key)
        assert route and route[-1][2] == choices[key] and terrain[route[-1][1]] == ">"
        budgets.append(dict(frame=r["frame"], charge=budget, food=r["hud"]["nutrients"], player=player,
                            nearest_battery=closest[1], battery_distance=closest[0],
                            minimum_for_positive_exit=needed, charge_short=needed-budget,
                            route_at_minimum=[dict(cell=c, charge=q) for _, c, q in route]))
    assert [entry["charge_short"] for entry in budgets] == [2, 1, 12]
    return dict(peak_picture=peak["image_sha256"], verified_static_maps=len(playable),
                resources=budgets, depletion_frame=best_attempt["depleted_frame"])


def analyze():
    ids = json.loads((STUDY / "identity.json").read_bytes())
    summary, turns = read_game(STUDY / "july", "2026-07-23", ids["candidate"], ids["candidate_agent"])
    assert summary["clean"] and summary["peak"] == 4056
    rows = {r["frame"]: r for r in turns}
    attempt = max(summary["attempts"], key=lambda a: a["peak"])
    return dict(notebook=ids["candidate"], opening_choice=approach(rows), last_floor=floor_budget(rows, attempt))


if __name__ == "__main__":
    print(json.dumps(analyze(), indent=2))
