"""Compare two observed floor-eight choices and locate the closest battery on the selected agent's last floor."""

import gzip
import json

from score import HERE, action, accepted, observed_crossing, optical
from verify import first_moves, walking_distances


def load(folder):
    with gzip.open(folder / "run.json.gz") as f:
        data = json.load(f)
    return data, {r["frame"]: r for r in data["turns"]}


def add_observed_changes(path, starting):
    balance = starting
    gains = []
    for old, new in zip(path, path[1:]):
        assert new["frame"] - old["frame"] == 4 and accepted(new, old)
        change = new["hud"]["battery"] - old["hud"]["battery"]
        assert change in (-1, 0, 5, 10)
        assert max(old["hud"]["battery"], new["hud"]["battery"]) < 49
        balance = min(49, balance + change)
        assert balance > 0
        if change > 0:
            gains.append({"frame": new["frame"], "charge_gained": change})
    return balance, gains


def study():
    selected, a = load(HERE.parent / "maze-next-floor/april-control-repeat")
    earlier, b = load(HERE.parent / "maze-harvest-memory/april")
    assert selected["practice"]["seed"] == earlier["practice"]["seed"]
    first, other = 10184, 3456
    assert a[first]["hud"]["floor"] == b[other]["hud"]["floor"] == 8
    offset = 0
    while True:
        new, old = a[first + offset], b[other + offset]
        assert new["maze_tiles"] == old["maze_tiles"] and len(new["maze_tiles"]) == 600
        assert new["hud"]["battery"] - old["hud"]["battery"] == 9
        assert new["hud"]["nutrients"] == old["hud"]["nutrients"]
        if action(new) != action(old):
            break
        assert accepted(a[new["frame"] + 4], new) and accepted(b[old["frame"] + 4], old)
        offset += 4
    runs = [observed_crossing(r, t + offset) for r, t in [(a, first), (b, other)]]
    assert all(runs)
    starts = [r[0] for r in runs]
    exits = [r[-1] for r in runs]
    assert exits[0]["hud"]["nutrients"] == exits[1]["hud"]["nutrients"]
    peak = max(selected["attempts"], key=lambda att: att["peak"]["score"])["peak"]
    terminal = a[peak["frame"]]
    assert (
        terminal["image_sha256"] == peak["sha256"]
        and terminal["hud"]["score"] == peak["score"]
        and optical(HERE.parent / "maze-next-floor/april-control-repeat", terminal)
    )
    distances = walking_distances(terminal["maze_tiles"])
    later = [a[f] for f in range(exits[0]["frame"], peak["frame"] + 1, 4)]
    simulated, gains = add_observed_changes(runs[1], starts[0]["hud"]["battery"])
    pickups = gains[:2]
    cells = []
    for pickup in pickups:
        cell = b[pickup["frame"]]["maze_tiles"].index("@")
        assert pickup["charge_gained"] == 5 and starts[1]["maze_tiles"][cell] == "b"
        cells.append(cell)
        pickup["cell"] = cell
    left, right = cells
    assert abs(left % 30 - right % 30) + abs(left // 30 - right // 30) == 1
    carry, _ = add_observed_changes(later, simulated)
    return dict(
        observed=dict(
            matching_grids=1 + offset // 4,
            matching_controls=offset // 4,
            forks=[
                dict(
                    frame=r["frame"],
                    hud=r["hud"],
                    chosen=action(r),
                    stationary_by_first_move=first_moves(
                        r["maze_tiles"], r["hud"]["battery"]
                    ),
                )
                for r in starts
            ],
            exits=[dict(frame=r["frame"], hud=r["hud"]) for r in exits],
            earlier_path_first_two_pickups=pickups,
            selected_peak=dict(
                frame=peak["frame"],
                picture=peak["sha256"],
                **terminal["hud"],
                walk_to_nearest=distances,
            ),
        ),
        conditional=dict(
            assumption="Apply the earlier observed charge changes from the selected fork's balance, then the selected run's observed changes from floor nine. Cap at 49. Moving flowers and later controls could change under live play.",
            floor_nine=simulated,
            later_receipts=len(later) - 1,
            floor_sixteen=carry,
        ),
    )


if __name__ == "__main__":
    print(json.dumps(study(), indent=2))
