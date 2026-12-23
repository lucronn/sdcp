"""Find the last decision that still offered a clear one-second route from the actual camera."""

import json
import sys
from argparse import ArgumentParser
from functools import lru_cache
from pathlib import Path

from measure import HERE, accepted, keys_at, parsed, picture, read
from pictured_escape import HORIZON, longest, projected_clearance

def decision(race, packets, agent, frame, omission=None):
    old, now = [
        agent.race_colors(picture(race, packets[f]["image"], agent))
        for f in (frame - 4, frame)
    ]
    car = agent.track_player(now.car, now.filled)
    speed = agent.road_shift(
        agent.road_marks(old.hazards), agent.road_marks(now.hazards), 4, 256
    )
    stripe = agent.scoring_stripe_center(now.line)
    if not car or not speed or speed[1] < 2 or stripe is None:
        return {"frame": frame, "observed_motion": False}
    mask = agent.confirmed_road_edges(now.hazards, now.mixed)
    clear = lru_cache(maxsize=None)(projected_clearance(mask, speed[0]))
    queue = [accepted(packets[frame]["program"], t) for t in range(frame, frame + 4)]
    selected = keys_at(race, frame)
    assert selected is not None
    candidates = {"free_after_queue": queue, "after_selected": queue + selected}
    if omission is not None:
        candidates["after_omission"] = queue + omission
    paths = {key: longest(clear, car, keys, stripe) for key, keys in candidates.items()}
    return {
        "frame": frame,
        "image": packets[frame]["image"],
        "car": list(car),
        "speed": list(speed),
        "stripe": stripe,
        "queue": queue,
        "selected": selected,
        "routes": paths,
    }


def screen(race, player, kit):
    sys.path[:0] = [str(player), str(kit)]
    import agent

    packets = {r["frame"]: r for r in parsed(race, "packets.jsonl")}
    result = {}
    for case in ("first", "fifth"):
        target = read(HERE / "choices.json")[case]
        rows = []
        for frame in range(target["frame"] - 20, target["frame"] + 1, 4):
            omission = target["replacement_keys"] if frame == target["frame"] else None
            rows.append(decision(race, packets, agent, frame, omission))
        result[case] = rows
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for n in ("original", "player", "kit"):
        cli.add_argument(n, type=Path)
    cli.add_argument("--check", action="store_true")
    a = cli.parse_args()
    result = screen(a.original, a.player, a.kit)
    dest = HERE / "clearance.json"
    if a.check:
        assert result == read(dest)
    else:
        dest.write_text(json.dumps(result, indent=2) + "\n")
    for case, rows in result.items():
        print(
            case,
            [
                (r["frame"], [x["clear_ticks"] for x in r.get("routes", {}).values()])
                for r in rows
            ],
        )
