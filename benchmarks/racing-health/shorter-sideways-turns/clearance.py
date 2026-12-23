"""Check how far each registered reply stays clear on its shared starting photograph."""

from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import json
import sys
from experiment import HERE, PREVIOUS, ROADS, read
from score import keys_at, parsed
from registered_camera import picture


def projected(originals, player, kit):
    sys.path[:0] = [str(player), str(kit)]
    import agent

    assert (
        sha256(Path(agent.__file__).read_bytes()).hexdigest()
        == read(PREVIOUS / "builds.json")["trial"]["agent"]
    )
    previous = read(PREVIOUS / "results.json")["roads"]
    targets = read(HERE / "choices.json")
    output = {}
    for road in ROADS:
        row = previous[road]
        race = originals / row["selected"] / road / (road + "-release")
        one, two = (targets[k + "-" + road] for k in ("one", "two"))
        f = one["frame"]
        packets = {p["frame"]: p for p in parsed(race, "packets.jsonl")}
        assert packets[f]["image"] == one["image"] == two["image"]
        old, now = [
            agent.race_colors(picture(race, packets[t]["image"], agent))
            for t in (f - 4, f)
        ]
        car = agent.track_player(now.car, now.filled)
        stripe = agent.scoring_stripe_center(now.line)
        speed, matches = agent.road_shift(
            agent.road_marks(old.hazards), agent.road_marks(now.hazards), 4, 256
        )
        assert matches >= 2 and speed > 0 and car and stripe is not None
        mask = agent.confirmed_road_edges(now.hazards, now.mixed)
        clear = lru_cache(maxsize=None)(agent.race_projected_clearance(mask, speed))
        queue = keys_at(race, f - 4)
        alternatives = {
            "control": one["original_keys"],
            "one": one["replacement_keys"],
            "two": two["replacement_keys"],
            "three": one["longer_keys"],
        }
        routes = {
            name: agent.ranked_route(
                clear,
                car,
                queue + reply,
                stripe,
                keys=agent.RACE_KEYS,
                translate=agent.race_translate,
                horizon=20,
            )
            for name, reply in alternatives.items()
        }
        output[road] = {
            "frame": f,
            "image": one["image"],
            "car": car[:2],
            "stripe": stripe,
            "scroll": speed,
            "matched_marks": matches,
            "routes": routes,
        }
    return output


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for n in ("originals", "player", "kit"):
        p.add_argument(n, type=Path)
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    d = projected(a.originals.resolve(), a.player.resolve(), a.kit.resolve())
    d = json.loads(json.dumps(d))
    if a.check:
        assert d == read(HERE / "clearance.json")
    else:
        (HERE / "clearance.json").write_text(json.dumps(d, indent=2) + "\n")
    print(
        {n: {k: v["clear_ticks"] for k, v in r["routes"].items()} for n, r in d.items()}
    )
