"""Measure the best possible exit charge using only the visible stationary batteries."""
from argparse import ArgumentParser
from collections import deque
import json
from pathlib import Path


def neighbors(board, player):
    for offset in (-30, 30, -1, 1):
        cell = player + offset
        if 0 <= cell < len(board) and abs(player % 30 - cell % 30) <= 1 and board[cell] != "#":
            yield cell


def stationary(board, initial):
    """Shortest walk for each exact set of batteries. Ignore the charge cap for an upper bound."""
    start, stairs = board.index("@"), board.index(">")
    batteries = [i for i, tile in enumerate(board) if tile == "b"]
    assert len(board) == 600 and not set(board) - set('#.@bf>') and len(batteries) <= 5
    pickups = {cell: 1 << index for index, cell in enumerate(batteries)}
    queue = deque([(start, 0, 0)])
    seen = {(start, 0)}
    exits = {}
    closest = None
    while queue:
        pos, used, distance = queue.popleft()
        if pos == stairs:
            exits[used] = distance
            continue
        for cell in neighbors(board, pos):
            mask = used | pickups.get(cell, 0)
            if cell in pickups and closest is None:
                closest = distance + 1
            if (cell, mask) not in seen:
                seen.add((cell, mask))
                queue.append((cell, mask, distance + 1))
    # A battery adds five instead of consuming one ordinary move.
    best = max(initial - length + 6 * mask.bit_count() for mask, length in exits.items())
    return dict(nearest_battery=closest, shortest_exit=min(exits.values()), upper_bound=best,
                shortest_by_pickups=[dict(batteries=[p for p, bit in pickups.items() if bit & mask],
                                          moves=length, charge_bound=initial - length + 6 * mask.bit_count())
                                     for mask, length in sorted(exits.items())])


def measure(rows):
    def at(frame):
        row = rows[frame // 4 - 1]
        assert row["frame"] == frame
        return row

    first, entry, last = (at(frame) for frame in (3088, 3372, 3380))
    assert first["hud"] == dict(floor=12, battery=28, nutrients=15, score=180)
    assert entry["hud"] == at(3376)["hud"] == dict(floor=13, battery=1, nutrients=15, score=195)
    assert entry["maze_tiles"] == at(3376)["maze_tiles"] and last["hud"]["battery"] == 0
    assert last["hud"]["score"] == 195 and last["hud"]["floor"] == 13
    costs = []
    for frame in range(first["frame"], entry["frame"], 4):
        before, after = at(frame), at(frame + 4)
        assert before["hud"]["nutrients"] == after["hud"]["nutrients"] == 15
        change = after["hud"]["battery"] - before["hud"]["battery"]
        if change:
            assert change in (5, -1)
            if change == 5:
                assert before["maze_tiles"][after["maze_tiles"].index("@")] == "b"
            costs.append(change)
    floor12 = stationary(first["maze_tiles"], 28)
    floor13 = stationary(entry["maze_tiles"], 1)
    assert len(costs) == 39 and costs.count(5) == 2 and sum(costs) == -27
    assert floor12["upper_bound"] == 1 and floor13["nearest_battery"] == 9
    landmarks = [dict(frame=row["frame"], seconds=row["seconds"], jpeg=row["image_sha256"], **row["hud"])
                 for row in (first, entry, last)]
    return dict(landmarks=landmarks, paid_turns=len(costs), battery_pickups=costs.count(5),
                floor_twelve=floor12, floor_thirteen=floor13)


if __name__ == "__main__":
    from fresh import HERE, load_case, read
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("cache", type=Path)
    args = cli.parse_args()
    if not __debug__:
        cli.error("Run with assertions enabled")
    args.cache.mkdir(parents=True, exist_ok=True)
    plan = read(HERE / "series.json")
    index = read(HERE / "series-archives.json")
    rows, _, card, _, _ = load_case("dec01", "parent", plan, index, args.cache)
    evidence = measure(rows)
    assert card["peak"]["frame"] == evidence["landmarks"][1]["frame"]
    print(json.dumps(evidence, indent=2))
