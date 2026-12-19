"""Count emergency turns while replaying every actual trial decision and its input receipt."""

from collections import Counter
import json
from pathlib import Path
import sys
from unittest.mock import patch

from audit import HERE
from archived_trail_player import archived_player


def replay(runtime, kit, source):
    ids = json.loads((HERE / "identity.json").read_bytes())
    player, growing_trail, catalog, observations, served = archived_player(
        runtime, kit, source, ids
    )
    original = growing_trail.escape_turn
    calls = Counter()
    changed = []

    def observe_escape(start, heading, occupied, size, wrap):
        direction = original(start, heading, occupied, size, wrap)
        calls["checked"] += 1
        if direction is not None:
            trail = player.unfamiliar.trail
            blocked = growing_trail.neighbor(start, heading, size, wrap)
            open_side = growing_trail.neighbor(start, direction, size, wrap)
            assert blocked is None or blocked in occupied
            assert open_side is not None and open_side not in occupied
            changed.append(
                dict(
                    frame=obs.frame,
                    key=trail.keys[direction],
                    picture=row["image_sha256"],
                    head=trail.head,
                    from_cell=start,
                    blocked=blocked,
                    open_side=open_side,
                    food=trail.food,
                )
            )
        return direction

    with patch.object(growing_trail, "escape_turn", observe_escape):
        count = 0
        for obs, row in observations:
            reply = player.step(obs, catalog)
            assert (reply.tool, reply.params) == (row["tool"], row["params"]), obs.frame
            count += 1
            if changed and changed[-1]["frame"] == obs.frame:
                assert reply.tool == "press_key" and reply.params == {
                    "key": changed[-1]["key"]
                }
    return dict(
        notebook=served["notebook"],
        identical_decisions=count,
        fallback_checks=calls["checked"],
        emergency_presses=len(changed),
        turns=changed,
    )


if __name__ == "__main__":
    runtime, kit = map(Path, sys.argv[1:])
    print(
        json.dumps(
            {
                k: replay(runtime, kit, HERE / f"trial-{k}.tar.xz")
                for k in ("wide", "fresh")
            },
            indent=2,
        )
    )
