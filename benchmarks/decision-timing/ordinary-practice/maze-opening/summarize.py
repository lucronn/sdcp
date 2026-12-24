"""Compare each opening with its paired control and apply the registered timing thresholds."""
from argparse import ArgumentParser
import json
from pathlib import Path
from statistics import median


def read(path):
    return json.loads(path.read_bytes())


def reduction(before, after):
    return 100 * (before - after) / before


def complete_start(arm):
    first = arm["opening"][0]
    receipt = first["next_input_receipt"] or {}
    return (arm["steps"] == 59 and not arm["missing"]
            and arm["drawn_frames"] == 240 and arm["seconds"] == 12
            and first["frame"] == 4 and first["next_frame"] == 8 and receipt.get("ok") is True
            and receipt.get("tool") == first["action"][0] and receipt.get("frame") == first["next_frame"])


def summarize(timed_capture, optimization):
    if (timed_capture["notebook"] != optimization["notebook"]
            or timed_capture["host"] != optimization["host"]):
        raise ValueError("Timing study and candidate comparison used different hosts or controls")

    captures = {}
    for day, board in timed_capture["boards"].items():
        ordinary, timed = board["ordinary"], board["timed"]
        first = timed["opening"][0]
        captures[day] = {
            "ordinary_replies": ordinary["steps"],
            "timed_replies": timed["steps"],
            "same_pictures": board["matching_pictures"],
            "same_moves": board["matching_actions"],
            "first_round_trip_ms": [ordinary["opening"][0]["round_trip_ms"], first["round_trip_ms"]],
            "timed_first_intervals_ms": {
                key: first["intervals_ns"][key] / 1e6
                for key in ("prepare_ns", "ready_to_agent_ns", "agent_ns", "agent_to_return_ns")
            },
        }

    if set(optimization["boards"]) != {"august", "january", "may", "july"}:
        raise ValueError("Missing registered candidate pair")
    decisions = []
    round_trips = []
    speed = {}
    for day, board in optimization["boards"].items():
        old, new = board["control"], board["candidate"]
        left, right = old["opening"][0], new["opening"][0]
        valid = board["first_picture_and_action_match"] and complete_start(old) and complete_start(new)
        outer = [left["round_trip_ms"], right["round_trip_ms"]]
        delta = reduction(*outer) if valid else None
        sample = {
            "valid": valid,
            "same_pictures": board["matching_pictures"],
            "same_moves": board["matching_actions"],
            "replies": [old["steps"], new["steps"]],
            "first_round_trip_ms": outer,
            "round_trip_reduction_percent": delta,
        }
        if day != "july":
            inner = [p["intervals_ns"]["agent_ns"] / 1e6 for p in (left, right)]
            inner_delta = reduction(*inner) if valid else None
            sample.update(first_participant_ms=inner, participant_reduction_percent=inner_delta)
            if valid:
                round_trips.append(delta)
                decisions.append(inner_delta)
        speed[day] = sample

    callback = median(decisions) if len(decisions) == 3 else None
    relay = median(round_trips) if len(round_trips) == 3 else None
    normal = speed["july"]["round_trip_reduction_percent"]
    complete = all(pair["valid"] for pair in speed.values())
    return {
        "host": optimization["host"],
        "timed_camera_pairs": captures,
        "candidate_pairs": speed,
        "all_pairs_complete_and_opening_matched": complete,
        "median_first_callback_reduction_percent": callback,
        "median_first_round_trip_reduction_percent": relay,
        "ordinary_first_round_trip_reduction_percent": normal,
        "passes_registered_speed_conditions": complete and callback >= 15 and relay >= 10 and normal > 0,
    }


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("timed_capture", type=Path)
    cli.add_argument("optimization", type=Path)
    args = cli.parse_args()
    print(json.dumps(summarize(read(args.timed_capture), read(args.optimization)), indent=2, allow_nan=False))
