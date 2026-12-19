"""Observe the actual navigator inputs, issued arrows and reserve calculation during practice."""

import json
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parent.parent / "maze-flower-arrivals"
sys.path.insert(0, str(BASE))
from play import main, serve


def attach(agent, log, log_row):
    nav = agent.dungeon
    mem = nav.room_memory
    flower = type(mem.arrivals)
    original_issued = flower.issued
    observe = type(mem).observe
    step = type(nav).step
    ledger = log.parent / "navigator.jsonl"
    reading = None

    def observed(room, cells, hud, obs, base, visible):
        nonlocal reading
        result = observe(room, cells, hud, obs, base, visible)
        reading = dict(
            cells="".join(cells),
            hud=dict(hud) if hud else {},
            visible=visible,
            reserve=room.reserves.target,
        )
        return result

    def issued(memory, frame, direction):
        offer = memory.reserve_offer
        result = original_issued(memory, frame, direction)
        if offer is not None and (frame, direction) == offer[:2]:
            log_row(
                dict(
                    kind="reserve_step",
                    frame=frame,
                    key=direction,
                    ordinary_exit=offer[3],
                    miss_exit=offer[4],
                    conditional_exit=offer[5],
                    reserve=offer[6],
                    recorded=offer[2] in memory.reserve_attempts,
                )
            )
        return result

    def decided(pilot, obs, **kwargs):
        nonlocal reading
        reading = None
        action = step(pilot, obs, **kwargs)
        info = {
            k: obs.info[k]
            for k in ("width", "height", "fps", "grid_frames", "remaining_s")
            if k in obs.info
        }
        if reading is None:
            info.update(
                {k: obs.info[k] for k in ("description", "controls") if k in obs.info}
            )
        row = dict(
            frame=obs.frame,
            elapsed_s=obs.elapsed_s,
            info=info,
            resolved=reading,
            require_match=kwargs.get("require_match", False),
            tool=action.tool if action else None,
            params=action.params if action else None,
        )
        with ledger.open("a") as sink:
            print(json.dumps(row, separators=(",", ":")), file=sink)
        return action

    type(mem).observe = observed
    type(nav).step = decided
    flower.issued = issued


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1].startswith("--serve"):
        serve(attach)
    else:
        main(__file__)
