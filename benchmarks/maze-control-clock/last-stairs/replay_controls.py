"""Replay the released camera through one frozen player until its first different control."""
from argparse import ArgumentParser
from contextlib import nullcontext
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch


def replay(source, kit, recording):
    sys.path[:0] = [str(source), str(kit)]
    import agent as player

    practice = json.loads((recording / "practice.json").read_bytes())
    registry = json.loads((kit / "games.json").read_bytes())
    brief = registry["games"]["blarglike"]
    width, height = registry["default_viewport"]
    game_seconds = practice["minutes"] * 60
    agent = player.Agent()
    same = 0
    first = None
    calls = []
    rule = getattr(player, "deadline_stair_step", None)
    def observe_rule(info, cells, position, exit_tile, hud, proposed):
        chosen = rule(info, cells, position, exit_tile, hud, proposed)
        remaining = info["remaining_s"]
        if 0 < remaining <= 5:
            path = player.dungeon_routes("".join(cells).replace("f", "#"), position).get(exit_tile)
            calls.append({"remaining_s": remaining, "floor": hud.get("floor"), "nutrients": hud.get("nutrients"),
                          "charge": hud.get("battery"), "steps_to_exit": path[0] if path else None,
                          "proposed": proposed, "chosen": chosen})
        return chosen
    # The maze branch uses the current decision JPEG, clock, original previous receipt and brief.
    # Once a move changes, later pictures describe the old run, so stop at that decision.
    watch = patch.object(player, "deadline_stair_step", observe_rule) if rule else nullcontext()
    with watch, (recording / "turns.jsonl").open() as turns:
        for line in turns:
            row = json.loads(line)
            key = row["image_sha256"]
            raw = (recording / "decision-pictures" / (key + ".jpg")).read_bytes()
            if sha256(raw).hexdigest() != key:
                raise ValueError(f"Damaged decision picture at {row['frame']}")
            info = dict(width=width, height=height, description=brief["description"],
                        controls=brief["controls"], remaining_s=round(game_seconds-row["seconds"], 2),
                        fps=row["fps"], grid_frames=row["grid_frames"])
            packet = SimpleNamespace(image=raw, elapsed_s=row["seconds"], frame=row["frame"],
                                     last_action=row["previous"], info=info)
            action = agent.step(packet, ())
            if (action.tool, action.params) != (row["tool"], row["params"]):
                first = {"frame": row["frame"], "seconds": row["seconds"], "picture": key,
                         "recorded": [row["tool"], row["params"]], "replayed": [action.tool, action.params]}
                break
            same += 1
    return {"agent": sha256((source / "agent.py").read_bytes()).hexdigest(), "matched_before_change": same,
            "first_change": first, "recorded_decisions": practice["steps"], "final_rule_calls": calls}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source", "kit", "recording"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    print(json.dumps(replay(args.source.resolve(), args.kit.resolve(), args.recording.resolve()), indent=2))
