"""Replay the participant on the selected camera to its first change, or on its entire own run."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "flower-return"
sys.path.insert(0, str(PREVIOUS))
from series import game, read, restore_member, verified_game
from earlier import frames


def source(host, cache):
    cache.mkdir(parents=True, exist_ok=True)
    plan = read(HERE / "study.json")
    if host == "selected":
        index = read(PREVIOUS / "series-archives.json")
        rows, _, card = game("nov28", "parent", cache, read(PREVIOUS / "series.json"), index)
        assert card == read(PREVIOUS / "series-results.json")["boards"]["nov28"]["selected"]
        sources = index["pairs"]["ubuntu-nov28-parent"]
        stream = sources["parent-decisions.zst"]
    else:
        index = read(HERE / "archives.json")
        sources = index["pairs"][host + "-nov28"]
        record = restore_member(sources["practice-records.tar.gz"], index, cache)
        rows, _, card = verified_game(record, "trial", plan["days"]["nov28"][0], plan["seconds"],
                                      read(HERE / "package.json"))
        stream = sources["trial-decisions.zst"]
    return rows, card, stream, index


def replay(host, installed, kit, cache):
    pin = read(HERE / "package.json")
    assert sha256((installed / "agent.py").read_bytes()).hexdigest() == pin["agent"]
    sys.path[:0] = [str(installed), str(kit)]
    import agent

    rows, card, name, index = source(host, cache)
    camera = restore_member(name, index, cache)
    public = read(kit / "games.json")["games"]["blarglike"]
    info = {k: public[k] for k in ("description", "controls")}
    info.update(fps=20, grid_frames=4, width=1600, height=1000)
    player = agent.Agent()
    events = []
    original = agent.CrossingRoutes.wait_before_refill

    def observe(routes, cells, proposed, target, obs):
        choice = original(routes, cells, proposed, target, obs)
        if choice:
            position = cells.index("@")
            assert cells[position + routes.OFFSETS[agent.DUNGEON_KEYS.index(choice)]] == "#"
            events.append(dict(frame=obs.frame, seconds=obs.elapsed_s, jpeg=sha256(obs.image).hexdigest(),
                               position=position, charge=routes.last[2], reserve_target=target,
                               paid_moves=len(routes.steps), proposed=proposed, chosen=choice))
        return choice

    matched = 0
    with patch.object(agent.CrossingRoutes, "wait_before_refill", observe):
        for row, jpeg in frames(camera, rows):
            info["remaining_s"] = round(240 - row["seconds"], 2)
            obs = SimpleNamespace(frame=row["frame"], elapsed_s=row["seconds"], info=info, image=jpeg,
                                  last_action=row["previous"], held={"keys": [], "buttons": []})
            action = player.step(obs, [])
            if (action.tool, action.params) != (row["tool"], row["params"]):
                assert host == "selected" and len(events) == 1
                assert events[0]["frame"] == row["frame"] and events[0]["proposed"] == row["key"]
                assert (action.tool, action.params) == ("press_key", {"key": events[0]["chosen"]})
                assert player.dungeon.corridor is None
                break
            matched += 1
    assert matched == (671 if host == "selected" else card["replies"])
    return dict(host=host, notebook=pin["notebook"], camera_sha256=index["files"][name]["sha256"],
                matched=matched, changes=events)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("host", choices=("selected", "mac", "ubuntu"))
    for arg in ("installed", "kit", "cache"):
        cli.add_argument(arg, type=lambda value: Path(value).resolve())
    if not __debug__:
        cli.error("Run with checks enabled")
    print(json.dumps(replay(**vars(cli.parse_args())), indent=2))
