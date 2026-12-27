"""Reproduce an open approach and check the trial against the preceding three boards."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent / "second-return"
sys.path.insert(0, str(PARENT))
from measure_return import check_kit, read, replay_camera, trial_game
from check_repeat import selected
from verify_station import crossing, landmark, position
from verify_departure import OFFSETS, witnessed

FORK = 4012


def monitor(agent, events):
    original = agent.open_approach_exit

    def inspect(obs, cells, player, stairs, charge, proposed, reserve, first):
        key = original(obs, cells, player, stairs, charge, proposed, reserve, first)
        if key:
            blocked = tuple(2 if i == stairs else int(t == "#") for i, t in enumerate(cells))
            walls = tuple(t == "#" for t in cells)
            batteries = tuple(i for i, t in enumerate(cells) if t == "b")
            flowers = [i for i, t in enumerate(cells) if t == "f"]
            _, catch = agent.flower_intercept_board(blocked)
            prices = {}
            for move in (proposed, key):
                cell = player + OFFSETS[move]
                assert cells[cell] == "."
                left = agent.dungeon_charge_plan(walls, batteries, cell, stairs, charge-1)[0]
                possible = [tile for tile in flowers if catch(cell, tile, 5) > 0]
                prices[move] = dict(destination=cell, reserve=left, reachable_flowers=possible)
            assert prices[key]["reserve"] == reserve > prices[proposed]["reserve"]
            assert prices[key]["reachable_flowers"] and not prices[proposed]["reachable_flowers"]
            events.append(dict(frame=obs.frame, position=player, charge=charge, proposed=proposed,
                               chosen=key, options=prices, jpeg=sha256(obs.image).hexdigest()))
        return key

    return patch.object(agent, "open_approach_exit", inspect)


def earlier(cache):
    folder = cache / "second-return"
    folder.mkdir(exist_ok=True, parents=True)
    return trial_game(folder)


def compare(cache, installed, kit):
    check_kit(kit)
    trial = read(HERE / "package.json")
    assert trial["parent"] == read(PARENT / "package.json")["source"]
    rows, _, card, camera, index = earlier(cache)
    path = crossing(rows)
    assert card == read(PARENT / "results.json")["games"]["trial"]["card"]
    assert card["peak"]["score"] == 1075 and path["depleted"]["floor"] == 25
    i = FORK // 4 - 1
    assert all(witnessed(rows[j], rows[j+1]) for j in range(i, i+4))
    loop = [landmark(rows[j]) for j in (i, i+2, i+4)]
    assert [p["position"] for p in loop] == [289, 259, 289]
    assert [p["battery"] for p in loop] == [15, 14, 13]
    assert all((p["floor"], p["nutrients"]) == (23, 43) for p in loop)
    parent = replay_camera(installed, kit, cache / "second-return", camera, index, rows, trial, monitor=monitor)
    print("dec06", parent, file=sys.stderr, flush=True)
    fork = parent["first_change"]
    assert parent["matched"] == 1002 and fork["frame"] == FORK
    decision, = parent["decisions"]
    assert decision["frame"] == FORK and decision["jpeg"] == fork["jpeg"]
    assert decision["chosen"] == fork["trial"][1]["key"] == "ArrowDown"
    assert decision["proposed"] == fork["current"][1]["key"] == "ArrowUp"
    controls = {}
    for day in ("dec03", "dec04", "dec05"):
        (rows, _, card, _, camera), index = selected(day, cache)
        result = replay_camera(installed, kit, cache, camera, index, rows, trial, monitor=monitor)
        print(day, result["matched"], result["first_change"], file=sys.stderr, flush=True)
        assert result["first_change"] is None and result["matched"] == card["replies"] == 1199
        assert not result["decisions"]
        controls[day] = result
    return dict(parent=read(PARENT / "package.json")["notebook"], trial=trial["notebook"],
                loop=loop, original=parent, controls=controls)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("cache", "installed", "kit"):
        cli.add_argument(name, type=lambda path: Path(path).resolve())
    args = cli.parse_args()
    if not __debug__:
        cli.error("Assertions must be enabled")
    args.cache.mkdir(exist_ok=True, parents=True)
    print(json.dumps(compare(**vars(args)), indent=2))
