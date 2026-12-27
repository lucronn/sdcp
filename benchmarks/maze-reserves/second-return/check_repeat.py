"""Check the first changed choice on the detour camera and three complete control games."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent / "station-approach"
sys.path.insert(0, str(PARENT))
from verify_station import check_kit, crossing, load, position, read, replay_camera, selected

FORK = 4028


def monitor(agent, choices):
    original = agent.DungeonReversals.protect_exit

    def observe(walk, obs, cells, player, stairs, charge, proposed):
        key = original(walk, obs, cells, player, stairs, charge, proposed)
        if key:
            walls = bytes(tile == '#' for tile in cells)
            batteries = tuple(p for p, tile in enumerate(cells) if tile == 'b')
            previous = walk.steps[-2][2]
            reserve = agent.dungeon_charge_plan(walls, batteries, player, stairs, charge)
            repeated = agent.dungeon_charge_plan(walls, batteries, previous, stairs, charge - 1)
            choices.append(dict(frame=obs.frame, jpeg=sha256(obs.image).hexdigest(),
                                position=player, charge=charge, previous=previous, chosen=key,
                                proposed=proposed, reserve=reserve[0], repeated=repeated[0]))
        return key

    return patch.object(agent.DungeonReversals, "protect_exit", observe)


def compare(cache, installed, kit):
    check_kit(kit)
    trial = read(HERE / "package.json")
    assert trial["parent"] == read(PARENT / "package.json")["source"]
    rows, _, card, camera, index = load("mac", cache)
    outcome = crossing(rows)
    assert outcome["depleted"]["floor"] == 24 and outcome["floors"][-1]["battery"] == 3
    assert card["peak"]["score"] == 1032
    loop = [rows[f // 4 - 1] for f in range(FORK - 16, FORK + 17, 8)]
    assert [position(r) for r in loop] == [289, 259, 289, 259, 289]
    assert [r["hud"]["battery"] for r in loop] == [15, 14, 13, 12, 11]
    assert all(r["hud"]["nutrients"] == 43 and r["hud"]["floor"] == 23 for r in loop)
    detour = replay_camera(installed, kit, cache, camera, index, rows, trial, monitor=monitor)
    print("detour", detour, file=sys.stderr, flush=True)
    change = detour["first_change"]
    assert detour["matched"] == 1006 and change["frame"] == FORK
    assert change["current"][1]["key"] == "ArrowUp" and change["trial"][1]["key"] == "ArrowDown"
    choice, = detour["decisions"]
    assert choice["frame"] == FORK and choice["jpeg"] == change["jpeg"]
    assert (choice["reserve"], choice["repeated"]) == (5, 3)
    controls = {}
    for case in ("dec03", "dec04", "dec05"):
        (rows, _, card, _, camera), index = selected(case, cache)
        result = replay_camera(installed, kit, cache, camera, index, rows, trial, monitor=monitor)
        print(case, result["matched"], result["first_change"], file=sys.stderr, flush=True)
        assert result["first_change"] is None and result["matched"] == card["replies"] == 1199
        assert not result["decisions"]
        controls[case] = result
    return dict(parent=read(PARENT / "package.json")["notebook"], trial=trial["notebook"],
                detour=detour, controls=controls)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("cache", "installed", "kit"):
        cli.add_argument(name, type=lambda path: Path(path).resolve())
    args = cli.parse_args()
    if not __debug__:
        cli.error("Assertions must be enabled")
    args.cache.mkdir(exist_ok=True, parents=True)
    print(json.dumps(compare(**vars(args)), indent=2))
