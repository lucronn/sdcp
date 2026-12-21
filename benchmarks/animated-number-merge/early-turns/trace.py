"""Replay the exact delivered observations and mark the trial's early arrows."""

import argparse
import gzip
import json
import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from benchmark import worker
from check import classify_move


def trace(run, sdk, modules, study, shadow):
    sys.path.insert(0, str(modules))
    import agent

    with gzip.open(study / "boards.jsonl.gz", "rt") as stream:
        rows = list(map(json.loads, stream))
    lookup = {r["frame"]: i for i, r in enumerate(rows)}
    original = agent.SlidingPuzzle.early_turn
    events = []

    def mark(player, image, board, obs, now):
        prior = player.motion
        direction = original(player, image, board, obs, now)
        if direction is None:
            return None
        i = lookup[obs.frame]
        preceding = rows[lookup[prior.frame]]
        current = rows[i]
        event = {
            "prior_frame": prior.frame,
            "frame": obs.frame,
            "seconds": now,
            "prior_key": preceding["key"],
            "arrow": player.keys[direction],
            "before": [2**v if v else 0 for v in prior.board],
            "geometry": player.confirmed_geometry,
            "picture": current["image_sha256"],
            "possible_boards": len(player.settling[1]),
            "previous_picture": preceding["image_sha256"],
        }
        events.append(event)
        if not shadow:
            return direction
        following = next((j for j in range(i + 1, len(rows)) if rows[j]["key"]), None)
        if following is not None:
            event["following_frame"] = rows[following]["frame"]
            event["following_arrow"] = rows[following]["key"]
            event["preceding_slide"] = classify_move(
                rows[lookup[prior.frame] : following + 1]
            )[0]
        player.settling = None
        return None

    with patch.object(agent.SlidingPuzzle, "early_turn", mark):
        verified = worker(run, sdk, modules, 0, compare_until_change=True)
    assert verified["first_change"] is None and verified["matching_prefix"] == len(rows)
    return {"matched_controls": len(rows), "shadow": shadow, "events": events}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("run", "sdk", "modules", "study"):
        p.add_argument(arg, type=lambda s: Path(s).resolve())
    p.add_argument("--shadow", action="store_true")
    print(json.dumps(trace(**vars(p.parse_args())), indent=2))
