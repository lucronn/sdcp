"""Measure when the pictured-pair exception actually ran during a frozen-player replay."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from replay_controls import replay


def explain(stage, folder):
    sys.path[:0] = [str(stage / "source"), str(stage / "kit")]
    import agent
    game = json.loads((folder / "practice.json").read_bytes())
    duration = 60 * game["minutes"]
    calls = []
    final_turns = 0
    rule = agent.deadline_stair_step
    pair = agent.two_flowers_ahead

    def examine(info, cells, player, stairs, hud, proposed):
        nonlocal final_turns
        remaining = info.get("remaining_s")
        if type(remaining) not in (int, float) or not 0 < remaining <= 5:
            return rule(info, cells, player, stairs, hud, proposed)
        final_turns += 1

        def record(board, passages, position, key, charge, frames, grid):
            keep = pair(board, passages, position, key, charge, frames, grid)
            # Record distance and affordability directly from this one observed board.
            flowers = []
            tile = position
            for steps in range(1, len(board)):
                tile = next((dest for dest, arrow in passages[tile] if arrow == key), None)
                if tile is None or board[tile] == ">":
                    break
                if board[tile] == "f":
                    flowers.append({"steps": steps, "tile": tile,
                                    "fits": charge > steps and frames >= (2 * steps + 1) * grid})
            calls.append({"seconds": round(duration - remaining, 2), "remaining_s": remaining,
                          "proposed": proposed, "pictured_floor": hud["floor"], "pictured_nutrients": hud["nutrients"],
                          "pictured_charge": charge, "flowers_on_line": flowers, "kept_for_pair": keep})
            return keep

        with patch.object(agent, "two_flowers_ahead", record):
            return rule(info, cells, player, stairs, hud, proposed)

    with patch.object(agent, "deadline_stair_step", examine):
        trace = replay(stage / "source", stage / "kit", folder)
    return {"candidate_agent": trace["agent"], "recorded_notebook": game["notebook_sha256"],
            "recorded_decisions": trace["recorded_decisions"], "matched_before_change": trace["matched_before_change"],
            "first_changed_move": trace["first_change"], "final_rule_calls": final_turns,
            "pair_checks": calls, "moves_kept_for_pair": sum(call["kept_for_pair"] for call in calls)}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("stage", type=Path)
    cli.add_argument("game", type=Path)
    args = cli.parse_args()
    print(json.dumps(explain(args.stage.resolve(), args.game.resolve()), indent=2))
