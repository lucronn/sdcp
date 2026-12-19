"""Find new stair opportunities during normal routing and independently check what actually followed."""

from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

from replay import HERE, game, replay

sys.path.insert(0, str(HERE.parent / "maze-stair-arrivals"))
from check import validate_window


def verify_windows(rows, cases):
    by_frame = {r["frame"]: r for r in rows}
    verified, missing = [], []
    for case in cases:
        start = case["frame"]
        window = []
        for frame in range(start, start + 25, 4):
            row = by_frame.get(frame)
            if row is None or not row.get("maze_tiles"):
                break
            window.append({**row, "raw": row["maze_tiles"], "corrections": []})
        crossing = (
            validate_window(
                window, case["first"], case["second"], case["middle"], case["stairs"]
            )
            if window
            else None
        )
        if crossing:
            verified.append(dict(**case, actual=crossing))
        else:
            missing.append(case)
    return dict(verified=verified, unverified=missing)


def survey(selected, trial, official, control, donors):
    ids = json.loads((HERE / "identity.json").read_bytes())
    for key, directory in (("selected", selected), ("candidate", trial)):
        assert (
            sha256((directory / "agent.py").read_bytes()).hexdigest()
            == ids[key + "_agent"]
        )
    sys.path[:0] = [str(selected), str(official)]
    import agent

    spec = importlib.util.spec_from_file_location("stair_candidate", trial / "agent.py")
    candidate = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = candidate
    spec.loader.exec_module(candidate)
    navigator = agent.DungeonNavigator()
    original = agent.dungeon_corridor
    cases = []

    def observed(obs, cells, state, key, **kwargs):
        pair = original(obs, cells, state, key, **kwargs)
        if pair is not None or navigator.corridor is not None:
            return pair
        active = navigator.active_charge_route
        reserve = navigator.room_memory.reserves.target
        radius = navigator.chase.radius
        if (
            active
            and reserve is None
            and agent.dungeon_stair_pair(obs, cells, state, key, radius)
        ):
            return pair
        proposed = candidate.dungeon_stair_pair(
            obs, cells, state, key, radius, charge_route=active, reserve=reserve
        )
        if proposed is not None:
            cases.append(
                dict(
                    frame=obs.frame,
                    charge=state[3],
                    charge_route=active,
                    reserve=reserve,
                    radius=radius,
                    first=key,
                    second=proposed.second_key,
                    middle=proposed.middle,
                    stairs=proposed.end,
                )
            )
        return pair

    agent.dungeon_corridor = observed
    try:
        actual = replay(navigator, control, donors)
    finally:
        agent.dungeon_corridor = original
    assert actual.get("first_changed") is None
    return dict(replay=actual, **verify_windows(game(control)["turns"], cases))


if __name__ == "__main__":
    selected, trial, official, control, *donors = [
        Path(p).resolve() for p in sys.argv[1:]
    ]
    print(json.dumps(survey(selected, trial, official, control, donors), indent=2))
