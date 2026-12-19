"""Measure food, chain length and collapses from the organizer's delivered pictures."""

import argparse
from bisect import bisect_right
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from measure_trail import board, contents, measure_run


def long_game(path, setting, frozen, seconds=600):
    files = contents(path)
    rules = json.loads((HERE.parent / "protocol.json").read_bytes())
    ids = json.loads(files["served.json"])
    assert ids["growing_trail"] == frozen["module"] and ids["agent"] == frozen["agent"]
    summary = measure_run(
        files,
        frozen["candidate"],
        setting["game"],
        setting["viewport"],
        setting["day"],
        seconds,
        rules["description"],
        rules["alternate_controls"],
        True,
    )
    packets = json.loads(files["pictures.json"])
    turns = [json.loads(line) for line in files["turns.jsonl"].splitlines()]
    timeline = {round(t * 20): key for p in packets for t, key in p["recent"]}
    cached = {}
    for key in set(timeline.values()):
        jpeg = files["pictures/" + key + ".jpg"]
        assert sha256(jpeg).hexdigest() == key
        cached[key] = board(jpeg, setting["viewport"])
    times = [r["frame"] for r in turns]
    events = summary.pop("events")
    event_frames = [r["confirmed_frame"] for r in events]
    resets = summary.pop("resets")
    by_minute = []
    for start in range(0, seconds, 60):
        ticks = [t for t in timeline if start * 20 < t <= (start + 60) * 20]
        by_minute.append(
            dict(
                minute=start // 60 + 1,
                photos=len(ticks),
                pickups=sum(start * 20 < t <= (start + 60) * 20 for t in event_frames),
                resets=sum(
                    start * 20 < r["frame"] <= (start + 60) * 20 for r in resets
                ),
                maximum=max((len(cached[timeline[t]][0]) for t in ticks), default=None),
            )
        )
    collisions = []
    for reset in resets:
        end = reset["frame"]
        # Distinct pictured poses leading up to the collapse. A missing source frame breaks the history.
        history = []
        last = None
        for tick in range(end - 1, max(0, end - 32), -1):
            if tick not in timeline:
                break
            key = timeline[tick]
            if key != last:
                body, food = cached[key]
                history.append((tick, key, body, food))
                last = key
        history.reverse()
        pictures = []
        prior = None
        for tick, key, body, food in history:
            entered = body - prior if prior is not None else set()
            head = list(next(iter(entered))) if len(entered) == 1 else None
            pictures.append(
                dict(
                    frame=tick,
                    sha256=key,
                    visible_length=len(body),
                    new_head_cell=head,
                    food=food,
                )
            )
            prior = body
        pos = bisect_right(times, end)
        nearby = turns[max(0, pos - 6) : pos]
        keys = [
            {
                "decision_frame": r["frame"],
                "tool": r["tool"],
                "key": r.get("key"),
                "previous_receipt": r["previous"],
            }
            for r in nearby
        ]
        collisions.append(
            dict(
                **reset,
                seconds=end / 20,
                preceding_pictures=pictures,
                recent_decisions=keys,
                nearby_maximum=max(
                    (r["visible_length"] for r in pictures), default=None
                ),
            )
        )
    ticks = sorted(timeline)
    gaps = [(a, b) for a, b in zip(ticks, ticks[1:]) if b - a > 1]
    edges = [0] + event_frames + [int(seconds * 20)]
    longest = max(zip(edges, edges[1:]), key=lambda pair: pair[1] - pair[0])
    return dict(
        **summary,
        seconds=seconds,
        first_turn=times[0],
        last_turn=times[-1],
        missing_decisions=summary["scheduled"] - len(turns),
        frame_gaps=gaps,
        last_visible_length=len(cached[timeline[ticks[-1]]][0]),
        longest_pickup_gap_s=(longest[1] - longest[0]) / 20,
        longest_pickup_gap_bounds_s=[longest[0] / 20, longest[1] / 20],
        by_minute=by_minute,
        confirmed_pickups=events,
        collapses=collisions,
    )


def check(roles, layouts):
    protocol = json.loads((HERE / "protocol.json").read_bytes())
    result = {}
    for layout in layouts:
        pair = {}
        for role in roles:
            path = (
                (HERE.parent / "early-identity.json")
                if role == "control"
                else HERE / "identity.json"
            )
            identity = json.loads(path.read_bytes())
            if role == "control":
                assert identity["candidate"] == protocol["parent"]
            pair[role] = long_game(
                HERE / f"{role}-{layout}.tar.xz",
                protocol["settings"][layout],
                identity,
                60 * protocol["minutes"],
            )
        if len(pair) > 1:
            parent, trial = pair["control"], pair["trial"]
            assert (
                trial["seed"] == parent["seed"]
                and trial["opening"] == parent["opening"]
            )
        result[layout] = pair
    if len(result) > 1:
        assert len(
            {next(iter(pair.values()))["seed"] for pair in result.values()}
        ) == len(result)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--roles", nargs="+", choices=("control", "trial"), default=["control"]
    )
    parser.add_argument(
        "--layouts", nargs="+", choices=("wide", "fresh"), default=["wide", "fresh"]
    )
    args = parser.parse_args()
    print(json.dumps(check(args.roles, args.layouts), indent=2))
