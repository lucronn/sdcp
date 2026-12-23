"""Replay the original camera and control receipts through the candidate's ordinary SDK entry point."""

from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import thread_time_ns


def replay(source, kit, game, *, decision_times=None, choices=None):
    sys.path[:0] = [str(source.resolve()), str(kit.resolve())]
    from agent import Agent
    from gga.protocol import Observation

    packets = json.loads((game / "pictures.json").read_bytes())
    turns = [json.loads(s) for s in (game / "turns.jsonl").read_bytes().splitlines()]
    seconds = json.loads((game / "practice.json").read_bytes())["game_s"]
    @lru_cache(maxsize=8)
    def picture(digest):
        data = (game / "pictures" / (digest + ".jpg")).read_bytes()
        if sha256(data).hexdigest() != digest:
            raise ValueError(f"Original JPEG differs from its recorded hash: {digest}")
        return data

    player = Agent()
    first_difference = None
    matches = 0
    for packet, turn in zip(packets, turns, strict=True):
        assert (
            packet["image"] == turn["image_sha256"] and packet["frame"] == turn["frame"]
        )
        if packet["info"]:
            info = packet["info"]
        t = packet["seconds"]
        observation = Observation(
            image=picture(packet["image"]),
            elapsed_s=t,
            info={**info, "remaining_s": seconds - t},
            frames=[(time, picture(key)) for time, key in packet["recent"]],
            held=packet["held"],
            last_action=turn["previous"],
            frame=packet["frame"],
        )
        if decision_times is None:
            chosen = player.step(observation, None)
        else:
            start = thread_time_ns()
            chosen = player.step(observation, None)
            decision_times.append(thread_time_ns() - start)
        if choices is not None:
            choices.append([chosen.tool, chosen.params])
        if (chosen.tool, chosen.params) == (turn["tool"], turn["params"]):
            matches += 1
        elif first_difference is None:
            first_difference = {
                "frame": turn["frame"],
                "seconds": t,
                "previous": [turn["tool"], turn["params"]],
                "candidate": [chosen.tool, chosen.params],
                "jpeg": packet["image"],
            }
    return {
        "recording": game.name,
        "turns": len(packets),
        "matching": matches,
        "first_difference": first_difference,
    }


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("source", "kit", "game"):
        cli.add_argument(key, type=Path)
    args = cli.parse_args()
    print(json.dumps(replay(args.source, args.kit, args.game), indent=2))
