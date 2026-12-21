"""Count pictured slides for which every legal new tile gives the planner the same next move."""

import argparse
import gzip
import itertools
import json
import sys
from pathlib import Path

from check import classify_move


def common_move(agent, before, arrow):
    board = tuple(number.bit_length() - 1 if number else 0 for number in before)
    after, _ = agent.slide_move(board, agent.ARROWS.index(arrow))
    if after == board:
        return None
    answer = None
    for position, value in enumerate(after):
        if value:
            continue
        for new_rank in (1, 2):
            possible = after[:position] + (new_rank,) + after[position + 1 :]
            direction = agent.slide_direction(possible)
            if direction is None or (answer is not None and answer != direction):
                return None
            answer = direction
    return agent.ARROWS[answer] if answer is not None else None


def examine(agent, folder):
    with gzip.open(folder / "boards.jsonl.gz", "rt") as stream:
        rows = list(map(json.loads, stream))
    arrows = [i for i, row in enumerate(rows) if row["key"]]
    eligible = 0
    agreed = []
    for start, end in itertools.pairwise(arrows):
        if end - start != 3:
            continue
        sequence = rows[start : end + 1]
        if (
            sequence[1]["board"] != sequence[0]["board"]
            or sequence[2]["board"] is not None
            or classify_move(sequence)[0] != "verified"
        ):
            continue
        eligible += 1
        move = common_move(agent, sequence[0]["board"], sequence[0]["key"])
        if move is not None:
            agreed.append(
                {
                    "frame": sequence[0]["frame"],
                    "answer": move,
                    "following_live_move": sequence[-1]["key"],
                }
            )
    return {
        "verified_600_ms_moves_with_unreadable_middle": eligible,
        "same_move_for_every_possible_spawn": len(agreed),
        "matched_following_live_move": sum(
            r["answer"] == r["following_live_move"] for r in agreed
        ),
        "agreed": agreed,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("modules", type=Path, help="Materialized notebook modules")
    parser.add_argument(
        "game", type=Path, help="Game directory containing boards.jsonl.gz"
    )
    parser.add_argument(
        "--check", type=Path, help="Compare the result with a saved report"
    )
    args = parser.parse_args()
    sys.path.insert(0, str(args.modules.resolve()))
    import agent

    result = examine(agent, args.game)
    if args.check:
        assert result == json.loads(args.check.read_bytes())
    print(json.dumps(result, indent=2))
