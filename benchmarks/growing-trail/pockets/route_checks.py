"""Replay the actual candidate and count which food routes changed on the archived pictures."""

import argparse
import json
from pathlib import Path
from unittest.mock import patch

from verify_openings import HERE, board, empty_region, neighbor
from archived_trail_player import archived_player


def replay(runtime, kit, layout, minutes):
    ids = json.loads((HERE / "identity.json").read_bytes())
    rules = json.loads((HERE / "protocol.json").read_bytes())
    size = rules["settings"][layout]["viewport"]
    name = "ten" if minutes == 10 else "trial"
    archive = HERE / f"{name}-{layout}.tar.xz"
    player, trail, catalog, observations, served = archived_player(
        runtime, kit, archive, ids
    )
    original = trail.avoid_small_region
    checks, identical = 0, 0
    changes = []

    def observed(start, heading, intended, occupied, grid, wrap, needed):
        nonlocal checks
        checks += 1
        selected = original(start, heading, intended, occupied, grid, wrap, needed)
        if selected != intended:
            pictured, food = board(obs.image, size)
            assert grid == (25, 25) and wrap and needed == len(pictured)
            assert occupied == pictured | {start}
            before = len(empty_region(neighbor(start, intended), occupied))
            after = len(empty_region(neighbor(start, selected), occupied))
            assert before < needed <= after
            keys = player.unfamiliar.trail.keys
            expectation = (
                ("skip", {})
                if selected == heading
                else ("press_key", {"key": keys[selected]})
            )
            assert expectation == (row["tool"], row["params"])
            changes.append(
                dict(
                    frame=obs.frame,
                    picture=row["image_sha256"],
                    food=food,
                    body=needed,
                    start=start,
                    intended=keys[intended],
                    selected=keys[selected],
                    open_before=before,
                    open_after=after,
                    actual=row["tool"],
                )
            )
        return selected

    with patch.object(trail, "avoid_small_region", observed):
        for obs, row in observations:
            reply = player.step(obs, catalog)
            assert (reply.tool, reply.params) == (row["tool"], row["params"]), obs.frame
            identical += 1
    return dict(
        notebook=served["notebook"],
        identical=identical,
        tested_routes=checks,
        changed_routes=len(changes),
        changes=changes,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runtime", type=Path)
    parser.add_argument("kit", type=Path)
    parser.add_argument("--minutes", type=int, choices=(4, 10), default=10)
    args = parser.parse_args()
    print(
        json.dumps(
            {
                layout: replay(args.runtime, args.kit, layout, args.minutes)
                for layout in ("wide", "fresh")
            },
            indent=2,
        )
    )
