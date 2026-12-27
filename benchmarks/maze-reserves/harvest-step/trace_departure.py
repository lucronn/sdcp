"""Replay the installed player and record every harvest departure and confirmation."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "return-intercept"))
from other_mazes import read, replay_camera
from series import CONTROLS, restore_member, verified_game


def observe(agent, events):
    follow = agent.HarvestWalk.follow

    def check(walk, obs, cells, hud):
        reply = follow(walk, obs, cells, hud)
        if walk.sent:
            if reply in agent.DUNGEON_KEYS:
                events.append(dict(frame=obs.frame, seconds=obs.elapsed_s, key=reply,
                                   player=walk.state[1], flower=walk.flower, end=walk.destination,
                                   floor=walk.state[0], food=walk.state[2], charge=walk.state[3],
                                   jpeg=sha256(obs.image).hexdigest()))
            else:
                event = events[-1]
                assert event["frame"] == walk.frame + 4
                if reply == "skip":
                    event["credit_frame"] = obs.frame
                elif reply == "landed":
                    event["landing_frame"] = obs.frame
                else:
                    event["abandoned_frame"] = obs.frame
        return reply

    return patch.object(agent.HarvestWalk, "follow", check)


def load(host, cache):
    plan = read(HERE / "study.json")
    selected = host == "selected"
    index = read((CONTROLS if selected else HERE) / "archives.json")
    label = "ubuntu-nov25" if selected else host + "-nov25"
    role = "parent" if selected else "trial"
    pin = read(HERE / plan[role + "_package"])
    assert pin["notebook"] == read(HERE / plan["pins"][role])["notebook"]
    sources = index["pairs"][label]
    file = restore_member(sources["practice-records.tar.gz"], index, cache)
    rows, opening, card = verified_game(file, role, plan["days"]["nov25"][0], plan["seconds"], pin)
    return rows, opening, card, index, sources[role + "-decisions.zst"]


def replay(host, installed, kit, cache):
    cache.mkdir(parents=True, exist_ok=True)
    rows, _, card, index, camera = load(host, cache)
    pin = read(HERE / "package.json")
    result = replay_camera(installed, kit, cache, camera, index, rows, pin, monitor=observe)
    if host == "selected":
        assert result["matched"] == 23
        event, = result["decisions"]
        change = result["first_change"]
        assert event["frame"] == change["frame"] == 96 and change["jpeg"] == event["jpeg"]
        assert change["current"] == ["skip", {}] and change["trial"] == ["press_key", {"key": event["key"]}]
        assert event["key"] == "ArrowDown" and event["end"] == event["flower"] == 291
    else:
        assert result["first_change"] is None and result["matched"] == card["replies"]
    return dict(host=host, notebook=pin["notebook"], **result)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("host", choices=("selected", "mac", "ubuntu"))
    for arg in ("installed", "kit", "cache"):
        cli.add_argument(arg, type=lambda s: Path(s).resolve())
    if not __debug__:
        cli.error("Run with assertions enabled")
    print(json.dumps(replay(**vars(cli.parse_args())), indent=2))
