"""Check the trial on the other five selected maze recordings, stopping at any changed decision."""
from argparse import ArgumentParser
from contextlib import nullcontext
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace

from repeat import HERE, pictures, watch
from series import CONTROLS, HERE as PREVIOUS, game, load_game, read


def control(case, installed, kit, cache):
    camera = "ubuntu-" + case
    if case == "nov26":
        rows, _, card = load_game(CONTROLS, "ubuntu", cache, "parent")
        index = read(CONTROLS / "archives.json")
    else:
        plan = read(PREVIOUS / "series.json")
        index = read(PREVIOUS / "series-archives.json")
        rows, _, card = game(case, "parent", cache, plan, index)
        if "parent" in plan["days"][case][1]:
            camera += "-parent"
        else:
            index = read(CONTROLS / "archives.json")
    assert card["notebook"] == read(HERE.parents[1] / "ring-stacking/brief/package.json")["notebook"]
    assert card["replies"] == len(rows) == 1199 and card["receipts"] == 1198
    name = index["pairs"][camera]["parent-decisions.zst"]
    pin = read(HERE / "package.json")
    result = replay_camera(installed, kit, cache, name, index, rows, pin, monitor=watch)
    print(case, result["matched"], result["first_change"], file=sys.stderr, flush=True)
    return dict(result, selected=card)


def replay_camera(installed, kit, cache, name, index, rows, pin, *, monitor=None):
    """Use the complete installed player, checking only observed actions."""
    sys.path[:0] = [str(installed), str(kit)]
    import agent
    assert sha256(Path(agent.__file__).read_bytes()).hexdigest() == pin["agent"]
    config = read(kit / "games.json")["games"]["blarglike"]
    info = {k: config[k] for k in ("description", "controls")}
    info.update(fps=20, grid_frames=4, width=1600, height=1000)
    player = agent.Agent()
    matched, changed, events = 0, None, []
    with monitor(agent, events) if monitor else nullcontext():
        for row, jpeg in pictures(name, index, cache, rows):
            info["remaining_s"] = round(240 - row["seconds"], 2)
            obs = SimpleNamespace(frame=row["frame"], elapsed_s=row["seconds"], info=info, image=jpeg,
                                  last_action=row["previous"], held={"keys": [], "buttons": []})
            action = player.step(obs, [])
            if (action.tool, action.params) != (row["tool"], row["params"]):
                changed = dict(frame=row["frame"], current=[row["tool"], row["params"]],
                               trial=[action.tool, action.params], jpeg=row["image_sha256"])
                break
            matched += 1
    assert changed or matched == len(rows)
    return dict(matched=matched, first_change=changed, decisions=events,
                camera_sha256=index["files"][name]["sha256"])


def check(installed, kit, cache):
    cache.mkdir(parents=True, exist_ok=True)
    cases = {case: control(case, installed, kit, cache) for case in ("nov13", "nov18", "nov25", "nov26", "nov27")}
    return dict(notebook=read(HERE / "package.json")["notebook"], controls=cases,
                matched=sum(game["matched"] for game in cases.values()))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("installed", "kit", "cache"):
        cli.add_argument(name, type=lambda s: Path(s).resolve())
    if not __debug__:
        cli.error("Run with checks enabled")
    print(json.dumps(check(**vars(cli.parse_args())), indent=2))
