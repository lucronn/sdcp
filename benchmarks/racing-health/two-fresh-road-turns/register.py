"""Recover the two registered first-life choices from original packets and accepted keys."""

import json
import sys
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path

from experiment import HERE, PRIOR, TARGETS, read
from score import keys_at, parsed


def register(originals, player, kit):
    sys.path[:0] = [str(player), str(kit)]
    import agent

    assert (
        sha256(Path(agent.__file__).read_bytes()).hexdigest()
        == read(PRIOR / "builds.json")["selected-target"]["agent"]
    )
    moves = ([], ["ArrowLeft"], ["ArrowRight"], ["ArrowUp"], ["ArrowDown"])
    choices = {}
    for road, record in TARGETS.items():
        case = "turn-" + road
        race = originals / ("selected-" + road) / (road + "-player")
        d = record["decision"]
        f = d["frame"]
        packet = next(p for p in parsed(race, "packets.jsonl") if p["frame"] == f)
        turn = next(t for t in parsed(race, "turns.jsonl") if t["frame"] == f)
        data = (race / "pictures" / (d["image"] + ".jpg")).read_bytes()
        assert (
            sha256(data).hexdigest()
            == d["image"]
            == packet["image"]
            == turn["image_sha256"]
        )
        assert (
            read(race / "practice.json")["practice_racing_layout"]["seed"]
            == record["seed"]
        )
        keys = keys_at(race, f)
        queue = keys_at(race, f - 4)
        assert queue == d["queue"] and keys == d["selected"]
        route = d["routes"]["free_after_queue"]
        assert (
            route["clear_ticks"] == 20
            and d["routes"]["after_selected"]["clear_ticks"] == 6
        )
        assert [moves[i] for i in route["path"][:4]] == queue
        new = [moves[i] for i in route["path"][4:8]]
        first = next(i for i in range(4) if keys[i] != new[i])
        choices[case] = {
            "frame": f,
            "image": d["image"],
            "initial": [turn["tool"], turn["params"]],
            "replacement": ["sequence", {"steps": agent.race_key_steps(new)}],
            "original_keys": keys,
            "replacement_keys": new,
            "effect": f + 5 + first,
        }
    return choices


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("originals", "player", "kit"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--check", action="store_true")
    a = cli.parse_args()
    result = register(a.originals.resolve(), a.player.resolve(), a.kit.resolve())
    path = HERE / "choices.json"
    if a.check:
        assert result == read(path)
    else:
        path.write_text(json.dumps(result, indent=2) + "\n")
