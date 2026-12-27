"""Replay the released notebook's four original cameras with the new participant."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
SELECTED = HERE.parent / "harvest-step"
sys.path.insert(0, str(SELECTED))
from trace_departure import read
from fresh import load_case, replay_camera
from station_limit import stationary


def monitor(agent, choices):
    original = agent.station_approach

    def observe(obs, cells, player, stairs, charge, batteries):
        key = original(obs, cells, player, stairs, charge, batteries)
        if key:
            choices.append(dict(frame=obs.frame, jpeg=sha256(obs.image).hexdigest(), position=player,
                                charge=charge, chosen=key, ordinary=agent.dungeon_charge_route(
                                    cells, player, stairs, charge)))
        return key

    return patch.object(agent, "station_approach", observe)


def selected(case, cache):
    plan = read(SELECTED / "series.json")
    index = read(SELECTED / "series-archives.json")
    game = load_case(case, "trial", plan, index, cache, study=SELECTED)
    assert game[2] == read(SELECTED / "series-results.json")["boards"][case]["trial"]
    assert game[3]["notebook"] == read(SELECTED / "selection.json")["notebook"]
    return game, index


def check_kit(kit):
    files = read(HERE.parents[1] / "submission-output/public-roster/hosted-linux/inputs.json")["files"]
    assert len(files) == 102
    for path, digest in files.items():
        assert sha256((kit / path).read_bytes()).hexdigest() == digest


def compare(cache, installed, kit):
    check_kit(kit)
    trial = read(HERE / "package.json")
    results = {}
    for case in ("dec06", "dec03", "dec04", "dec05"):
        (rows, _, card, pin, camera), index = selected(case, cache)
        assert trial["parent"] == pin["source"]
        result = replay_camera(installed, kit, cache, camera, index, rows, trial, monitor=monitor)
        print(case, result["matched"], result["first_change"], file=sys.stderr, flush=True)
        if case == "dec06":
            change = result["first_change"]
            assert result["matched"] == 930 and change["frame"] == 3724
            assert change["current"][1]["key"] == "ArrowLeft" and change["trial"][1]["key"] == "ArrowUp"
            decision, = result["decisions"]
            assert decision["frame"] == change["frame"] and decision["jpeg"] == change["jpeg"]
            assert decision["ordinary"] == "ArrowLeft" and decision["chosen"] == "ArrowUp"
            for floor in (22, 23, 24):
                row = next(r for r in rows if (r.get("hud") or {}).get("floor") == floor)
                result[f"floor_{floor}"] = dict(frame=row["frame"], jpeg=row["image_sha256"],
                                               **row["hud"], **stationary(row["maze_tiles"], row["hud"]["battery"]))
        else:
            assert result["first_change"] is None and result["matched"] == card["replies"] == 1199
        results[case] = result
    return dict(selected=pin["notebook"], trial=trial["notebook"], boards=results)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("cache", "installed", "kit"):
        cli.add_argument(name, type=lambda path: Path(path).resolve())
    args = cli.parse_args()
    if not __debug__:
        cli.error("Assertions must be enabled")
    args.cache.mkdir(exist_ok=True, parents=True)
    print(json.dumps(compare(**vars(args)), indent=2))
