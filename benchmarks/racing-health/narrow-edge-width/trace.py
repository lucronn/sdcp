"""Reproduce the participant's requests and retain the pixels supporting each costly edge choice."""

from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "visible-cap"))
from race_packets import CATALOG, restore


def trace(race, *, stop=None):
    import agent

    current = {}
    events = []
    compared = 0
    allowed = 0
    side = agent.racing_side_contacts
    choose = agent.keep_wider_racing_turn

    def observe_side(mask, player, obs, speed, directions, touches=None):
        result = side(mask, player, obs, speed, directions, touches)
        if touches is not None:
            current.update(car=player, speed=speed, first_touch=result[0], frame=obs.frame)
        return result

    def observe_turn(x, center, ordinary, wider, sustained, clear, **evidence):
        nonlocal compared, allowed
        parent = choose(x, center, ordinary, wider, sustained, clear)
        compared += 1
        allowed += int(parent)
        chosen = choose(x, center, ordinary, wider, sustained, clear, **evidence)
        stay, wide = (agent.racing_scored_ticks(x, program, center) for program in (ordinary, wider))
        if parent and 2 * (stay - wide) > len(wider):
            assert current["frame"] == packet["frame"]
            px, py, health = current["car"]
            assert evidence["health"] == health
            touches = evidence["touches"]
            box = agent.brushed_racing_mark(touches, evidence["marks"])
            gap = py - 8 - (box[3] - 1) if box is not None and box[3] <= py - 8 else None
            event = dict(
                frame=packet["frame"],
                picture=packet["image"],
                car=[px, py],
                health=health,
                scroll=current["speed"],
                first_touch_tick=current["first_touch"] + 1,
                ordinary=list(ordinary),
                wider=list(wider),
                stripe_ticks=[stay, wide],
                touches=[list(b) for b in touches],
                obstacle=list(box) if box else None,
                front_to_near_edge_px=gap,
                kept_wider=chosen,
            )
            assert chosen == (health <= 0.5 or box is None or box[2] - box[0] >= 16)
            events.append(event)
        else:
            assert chosen == parent
        return chosen

    @lru_cache(maxsize=64)
    def photograph(key):
        raw = (race / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(raw).hexdigest() == key
        return raw

    catalog = None
    policy = agent.Agent()
    replies = 0
    with (
        patch.object(agent, "racing_side_contacts", observe_side),
        patch.object(agent, "keep_wider_racing_turn", observe_turn),
        (race / "packets.jsonl").open("rb") as packets,
        (race / "turns.jsonl").open("rb") as turns,
    ):
        for wire, logged in zip(packets, turns, strict=True):
            packet, turn = json.loads(wire), json.loads(logged)
            catalog = packet.get(CATALOG, catalog)
            obs = SimpleNamespace(**restore(packet, catalog, photograph))
            assert (obs.frame, packet["image"]) == (turn["frame"], turn["image_sha256"])
            current.clear()
            action = policy.step(obs, catalog)
            matches = [action.tool, action.params] == [turn["tool"], turn["params"]]
            replies += 1
            if stop is not None and obs.frame == stop:
                return dict(replies=replies, matched_at_stop=matches, events=events)
            assert matches, (race, obs.frame)
    assert stop is None and replies == 599
    return dict(replies=replies, compared_edges=compared, eligible_escapes=allowed, events=events)


def original_approaches(recordings):
    previous = json.loads((HERE.parent / "stripe-time-by-health" / "results.json").read_bytes())["roads"]
    result = {}
    for name in ("height1", "confirm11"):
        row = previous[name]
        frame = row["first_different_control"]
        folder = recordings / ("repeat" if "original_clock" in row else "roads") / name
        measured = trace(folder / (name + "-trial"), stop=frame)
        before = {
            e["frame"]: e for kind in ("kept_at_low_health", "over_budget") for e in row["steering"][kind]
        }
        for event in measured["events"]:
            old = before[event["frame"]]
            assert event["picture"] == old["picture"] and event["stripe_ticks"] == old["stripe_ticks"]
        assert measured["events"][-1]["frame"] == frame
        result[str(row["seed"])] = measured
    return result


if __name__ == "__main__":
    from argparse import ArgumentParser

    parser = ArgumentParser(description=__doc__)
    for key in ("recordings", "player", "kit"):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    sys.path[:0] = [str(args.player.resolve()), str(args.kit.resolve())]
    import agent

    expected = json.loads((HERE / "builds.json").read_bytes())["trial"]["agent"]
    assert sha256(Path(agent.__file__).read_bytes()).hexdigest() == expected
    print(json.dumps(original_approaches(args.recordings.resolve()), indent=2))
