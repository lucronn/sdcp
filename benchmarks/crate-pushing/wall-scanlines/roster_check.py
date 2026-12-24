"""Compare both readers on one mixed camera replay, preserving episode order.

The archived camera saves held state but omits the organizer's pending input
program. The replay leaves that field empty and records differences from the
original live controls separately from differences between the notebooks.
"""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path

from games import read
from replay import load_player, photos_for


def check(source, kit, record, role):
    load_player(source, kit, role)
    from agent import Agent
    from gga.protocol import Observation

    agent = Agent()
    results = {}
    for game in read(record / "practice.json")["game_order"]:
        folder = record / "games" / game
        pictures = photos_for(folder)
        packets = read(folder / "pictures.json")
        turns = [
            json.loads(line)
            for line in (folder / "turns.jsonl").read_bytes().splitlines()
        ]
        assert [r["frame"] for r in turns] == list(range(4, 600, 4))
        mismatches = []
        actions = []
        for t, p in zip(turns, packets, strict=True):
            assert t["frame"] == p["frame"] and t["image_sha256"] == p["image"]
            obs = Observation(
                frame=p["frame"],
                elapsed_s=p["seconds"],
                image=memoryview(pictures[p["image"]]).tobytes(),
                frames=[(s, memoryview(pictures[k]).tobytes()) for s, k in p["recent"]],
                info={**packets[0]["info"], "remaining_s": 30 - p["seconds"]},
                held=p["held"],
                last_action=t["previous"],
            )
            action = agent.step(obs, None)
            actions.append((action.tool, action.params))
            if (action.tool, action.params) != (t["tool"], t["params"]):
                mismatches.append(t["frame"])
        digest = sha256(
            json.dumps(actions, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        results[game] = dict(
            turns=len(turns), mismatched=mismatches, action_sha256=digest
        )
    return results


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for name in ("source", "kit", "record", "output"):
        p.add_argument(name, type=Path)
    p.add_argument("role", choices=("previous", "trial"))
    a = p.parse_args()
    result = check(a.source, a.kit, a.record, a.role)
    a.output.write_text(json.dumps(result, indent=2) + "\n")
    print({k: len(v["mismatched"]) for k, v in result.items()})
