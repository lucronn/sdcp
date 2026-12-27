"""Replay the selected notebook's four original Ubuntu cameras up to each first new key."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "second-return"
sys.path.insert(0, str(PREVIOUS))
from check_return_series import OFFSETS, paid_step, position, read
from check_repeat import check_kit
from fresh import load_case, replay_camera


def observe(agent, events):
    redirect = agent.PaidExitLoop.redirect

    def traced(loop, cells, player, stairs, proposed):
        key = redirect(loop, cells, player, stairs, proposed)
        if key:
            route = agent.dungeon_routes(cells, player)[stairs]
            assert proposed != key == route[1] and route[0] <= 2
            events.append(dict(frame=loop.frame, charge=loop.charge, path=list(loop.path), stairs=stairs,
                               proposed=proposed, chosen=key, steps_left=route[0]))
        return key

    return patch.object(agent.PaidExitLoop, "redirect", traced)


def inspect(rows, event):
    i = event["frame"] // 4 - 1
    row = rows[i]
    path = event["path"]
    assert event["charge"] == row["hud"]["battery"] > 24
    assert row["hud"]["floor"] < row["hud"]["nutrients"]
    assert [position(rows[j]) for j in range(i-8, i+1, 2)] == path
    assert all(paid_step(rows, j) for j in range(i-8, i, 2))
    assert path[-1] + OFFSETS[event["proposed"]] == path[-2]
    assert row["maze_tiles"].index(">") == event["stairs"]
    return dict(event, jpeg=row["image_sha256"], floor=row["hud"]["floor"], food=row["hud"]["nutrients"])


def selected(day, cache):
    plan = read(HERE / "series.json")
    index = read(HERE / plan["baseline"])
    game = load_case(day, "parent", plan, index, cache, study=HERE)
    assert game[2] == read(PREVIOUS / "series-results.json")["boards"][day]["selected"]
    return game, index


def replay(cache, installed, kit):
    check_kit(kit)
    plan = read(HERE / "series.json")
    package = read(HERE / "package.json")
    assert package["parent"] == read(HERE / plan["parent_package"])["source"]
    assert sha256((installed / "agent.py").read_bytes()).hexdigest() == package["agent"]
    result = {}
    for day in plan["days"]:
        (rows, _, card, _, camera), index = selected(day, cache)
        report = replay_camera(installed, kit, cache, camera, index, rows, package, monitor=observe)
        change = report["first_change"]
        if change:
            event, = report["decisions"]
            detail = inspect(rows, event)
            assert detail["frame"] == change["frame"] and detail["jpeg"] == change["jpeg"]
            assert change["current"] == ["press_key", {"key": event["proposed"]}]
            assert change["trial"] == ["press_key", {"key": event["chosen"]}]
            assert event["path"][::2] == [event["path"][0]] * 3
            assert event["path"][1] == event["path"][3]
            report["decisions"] = [detail]
        else:
            assert report["matched"] == card["replies"] == 1199 and not report["decisions"]
        print(day, report["matched"], change, file=sys.stderr, flush=True)
        result[day] = report
    return result


def run(measure):
    parser = ArgumentParser(description=measure.__doc__)
    for name in ("cache", "installed", "kit"):
        parser.add_argument(name, type=lambda s: Path(s).resolve())
    if not __debug__:
        parser.error("Run with assertions enabled")
    options = parser.parse_args()
    options.cache.mkdir(exist_ok=True, parents=True)
    print(json.dumps(measure(**vars(options)), indent=2))


if __name__ == "__main__":
    run(replay)
