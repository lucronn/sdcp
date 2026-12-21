"""Find confirmations of the previous grid in the repaired player's actual live observations."""

import argparse
import json
import sys
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch


def replay(run, modules):
    sys.path.insert(0, str(modules.resolve()))
    import agent

    rows = [
        json.loads(line) for line in (run / "turns.jsonl").read_bytes().splitlines()
    ]
    player = agent.SlidingPuzzle(agent.ARROWS)
    locate = agent.sliding_geometry
    read = agent.sliding_board
    calls = []

    def locating(image):
        grid = locate(image)
        calls.append(("located", grid, False))
        return grid

    def reading(image, grid):
        board = read(image, grid)
        calls.append(("read", grid, board is not None))
        return board

    events = []
    pending = 0
    with (
        patch.object(agent, "sliding_geometry", locating),
        patch.object(agent, "sliding_board", reading),
    ):
        for row in rows:
            key = row["image_sha256"]
            jpeg = (run / "pictures" / (key + ".jpg")).read_bytes()
            assert sha256(jpeg).hexdigest() == key
            image = agent.game_thumbnail(jpeg, 512)
            calls.clear()
            prior = player.confirmed_geometry
            tool, params = player.decide(image, row["seconds"])
            assert [tool, params] == [row["tool"], row["params"]], row["frame"]
            locations = [grid for kind, grid, _ in calls if kind == "located"]
            recovered = (
                prior
                and locations
                and locations[-1] != prior
                and calls[-1] == ("read", prior, True)
            )
            if recovered:
                if player.pending_recovery is not None:
                    pending += 1
                else:
                    events.append(
                        {
                            "frame": row["frame"],
                            "seconds": row["seconds"],
                            "image": key,
                            "tool": tool,
                            "params": params,
                            "restored": player.geometry,
                        }
                    )
    return {
        "matched_live_turns": len(rows),
        "pending_confirmations": pending,
        "restored_grids": len(events),
        "events": events,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("modules", type=Path)
    args = parser.parse_args()
    print(json.dumps(replay(args.run, args.modules), indent=2))
