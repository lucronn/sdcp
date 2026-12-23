"""Count the same steering reversal on the selected driver's 16 published road recordings."""

import json
import sys
from argparse import ArgumentParser
from functools import lru_cache
from pathlib import Path

from clearance import HORIZON, longest
from measure import HERE, PARENT, accepted, parsed, picture, read
from reach import KEYS, projected_clearance, translate


def survey(race, agent):
    packets = list(parsed(race, "packets.jsonl"))
    assert len(packets) == 599 and [p["frame"] for p in packets] == list(
        range(4, 2400, 4)
    )
    reversals = 0
    rows = []
    for previous, now, following in zip(packets, packets[1:], packets[2:]):
        frame = now["frame"]
        if not (following.get("last_action") or {}).get("ok"):
            continue
        queue = [accepted(now["program"], k) for k in range(frame, frame + 4)]
        reply = [accepted(following["program"], k) for k in range(frame + 4, frame + 8)]
        if queue[:3] != [[], [], []] or reply[:3] != [[], [], []]:
            continue
        if (queue[3], reply[3]) not in [(KEYS[1], KEYS[2]), (KEYS[2], KEYS[1])]:
            continue
        reversals += 1
        scene = agent.race_colors(picture(race, now["image"], agent))
        car = agent.track_player(scene.car, scene.filled)
        stripe = agent.scoring_stripe_center(scene.line)
        if not car or car[2] != 1.0 or stripe is None:
            continue
        outward = translate(car[0], car[1], KEYS.index(queue[3]))[0]
        if abs(outward - stripe) <= abs(car[0] - stripe):
            continue
        old = agent.race_colors(picture(race, previous["image"], agent))
        speed = agent.road_shift(
            agent.road_marks(old.hazards), agent.road_marks(scene.hazards), 4, 256
        )
        if not speed or speed[0] <= 0 or speed[1] < 2:
            continue
        mask = agent.confirmed_road_edges(scene.hazards, scene.mixed)
        clear = lru_cache(maxsize=None)(projected_clearance(mask, speed[0]))
        x, y = car[:2]
        for tick, keys in enumerate(queue + reply, 1):
            x, y = translate(x, y, KEYS.index(keys))
            if not clear(x, y, tick):
                break
        else:
            continue
        if tick <= len(queue):
            continue
        option = longest(clear, car, queue, stripe)
        if option["clear_ticks"] == HORIZON:
            rows.append(
                {
                    "frame": frame,
                    "image": now["image"],
                    "car": list(car[:2]),
                    "stripe": stripe,
                    "speed": list(speed),
                    "queue": queue,
                    "reply": reply,
                    "blocked_tick": tick,
                    "alternate_reply": [KEYS[n] for n in option["path"][4:8]],
                }
            )
    return {"decisions": len(packets), "reversals": reversals, "matches": rows}


def scan(roads, player, kit):
    sys.path[:0] = [str(player), str(kit)]
    import agent

    original = read(PARENT / "results.json")["fresh"]["roads"]
    result = {}
    for name, entry in original.items():
        race = roads / name / (name + "-release")
        assert entry["release"]["complete"]
        result[name] = dict(seed=entry["seed"], **survey(race, agent))
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("roads", "player", "kit"):
        cli.add_argument(key, type=Path)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    data = scan(args.roads, args.player.resolve(), args.kit.resolve())
    path = HERE / "reversals.json"
    if args.check:
        assert data == read(path)
    else:
        path.write_text(json.dumps(data, indent=2) + "\n")
    print(
        {
            v["seed"]: [m["frame"] for m in v["matches"]]
            for v in data.values()
            if v["matches"]
        }
    )
