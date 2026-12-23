"""Count pictured alternatives to upward steering across all eight original road recordings."""

import json
import sys
from argparse import ArgumentParser
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from experiment import HEALTH, HERE, PRIOR, read
from race_archives import unpack_archive
from registered_camera import picture
from score import parsed
from ranked_route import ranked_route

sys.path.insert(0, str(HEALTH / "refill-reach"))
from pictured_escape import HORIZON, KEYS, accepted, projected_clearance, translate


def alternatives(race, agent):
    packets = {p["frame"]: p for p in parsed(race, "packets.jsonl")}

    def colors(f):
        return agent.race_colors(picture(race, packets[f]["image"], agent))

    rows = []
    turns = parsed(race, "turns.jsonl")
    assert [r["frame"] for r in turns] == list(range(4, 2400, 4))
    for turn in turns:
        f = turn["frame"]
        keys = agent.escape_reply_keys(
            SimpleNamespace(tool=turn["tool"], params=turn["params"]), 4
        )
        if f == 4 or keys is None or KEYS[3] not in keys:
            continue
        q = [accepted(packets[f]["program"], t) for t in range(f, f + 4)]
        if any(k not in KEYS for k in q):
            continue
        now = colors(f)
        car = agent.track_player(now.car, now.filled)
        stripe = agent.scoring_stripe_center(now.line)
        if not car or stripe is None:
            continue
        motion = agent.road_shift(
            agent.road_marks(colors(f - 4).hazards),
            agent.road_marks(now.hazards),
            4,
            256,
        )
        if not motion or motion[0] <= 0 or motion[1] < 2:
            continue
        mask = agent.confirmed_road_edges(now.hazards, now.mixed)
        clear = lru_cache(maxsize=None)(projected_clearance(mask, motion[0]))
        x, y = car[:2]
        blocked = None
        for t, k in enumerate(q + keys, 1):
            x, y = translate(x, y, KEYS.index(k))
            if not clear(x, y, t):
                blocked = t
                break
        if blocked is None or blocked <= 4 or KEYS[3] not in keys[: blocked - 4]:
            continue
        route = ranked_route(
            clear, car, q, stripe, keys=KEYS, translate=translate, horizon=HORIZON
        )
        if route["clear_ticks"] != HORIZON:
            continue
        change = route["path"][4:8]
        if 3 not in change and any(i in (1, 2) for i in change):
            rows.append(
                {
                    "frame": f,
                    "image": packets[f]["image"],
                    "queue": q,
                    "ordinary": keys,
                    "alternative": [KEYS[i] for i in change],
                    "blocked_tick": blocked,
                    "car": list(car),
                    "scroll": list(motion),
                }
            )
    return rows


def inventory(assets, player, kit, scratch):
    sys.path[:0] = [str(player), str(kit)]
    import agent
    from hashlib import sha256

    assert (
        sha256(Path(agent.__file__).read_bytes()).hexdigest()
        == read(PRIOR / "builds.json")["camera-target"]["agent"]
    )
    manifest = read(PRIOR / "fresh-archives.json")
    original = read(PRIOR / "fresh.json")
    result = {}
    for road, r in original["roads"].items():
        assert r["complete"]
        group, case = r["selected"]["selected"].split("/")
        entry = manifest[group][case]
        with TemporaryDirectory(dir=scratch) as tmp:
            folder = Path(tmp) / case
            unpack_archive(entry, assets / entry["asset"], folder)
            rows = alternatives(folder / (road + "-player"), agent)
        result[road] = {"seed": r["seed"], "decisions": 599, "events": rows}
    return result


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for n in ("assets", "player", "kit", "scratch"):
        p.add_argument(n, type=Path)
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    data = inventory(
        *(getattr(a, n).resolve() for n in ("assets", "player", "kit", "scratch"))
    )
    dest = HERE / "upward-turns.json"
    if a.check:
        assert data == read(dest)
    else:
        dest.write_text(json.dumps(data, indent=2) + "\n")
    print({r["seed"]: [e["frame"] for e in r["events"]] for r in data.values()})
