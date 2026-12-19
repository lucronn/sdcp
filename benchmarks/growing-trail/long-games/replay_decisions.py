"""Count emergency turns while replaying every actual trial decision and its input receipt."""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch

from audit import HERE, contents


def replay(runtime, kit, source):
    ids = json.loads((HERE / "identity.json").read_bytes())
    for module, field in (("growing_trail.py", "module"), ("agent.py", "agent")):
        assert sha256((runtime / module).read_bytes()).hexdigest() == ids[field]
    sys.path[:0] = [str(runtime), str(kit)]
    from agent import Agent
    import growing_trail
    from gga.protocol import Observation, tools

    files = contents(source)
    served = json.loads(files["served.json"])
    assert (
        served["notebook"] == ids["candidate"]
        and served["growing_trail"] == ids["module"]
    )
    records = json.loads(files["pictures.json"])
    replies = list(map(json.loads, files["turns.jsonl"].splitlines()))
    duration = json.loads(files["practice.json"])["game_s"]
    info = records[0]["info"]
    catalog = tools(info["width"], info["height"])
    player = Agent()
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
                    picture=packet["image"],
                    head=trail.head,
                    from_cell=start,
                    blocked=blocked,
                    open_side=open_side,
                    food=trail.food,
                )
            )
        return direction

    with patch.object(growing_trail, "escape_turn", observe_escape):
        for packet, row in zip(records, replies, strict=True):
            frames = [(t, files["pictures/" + k + ".jpg"]) for t, k in packet["recent"]]
            obs = Observation(
                image=frames[-1][1],
                elapsed_s=packet["seconds"],
                frame=packet["frame"],
                info=dict(info, remaining_s=round(duration - packet["seconds"], 5)),
                frames=frames,
                held=packet["held"],
                last_action=row["previous"],
            )
            reply = player.step(obs, catalog)
            assert (reply.tool, reply.params) == (row["tool"], row["params"]), obs.frame
            if changed and changed[-1]["frame"] == obs.frame:
                assert reply.tool == "press_key" and reply.params == {
                    "key": changed[-1]["key"]
                }
    return dict(
        notebook=served["notebook"],
        identical_decisions=len(replies),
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
