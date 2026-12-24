"""Compare the two timed canvas pairs with the original missed camera receipts."""
from argparse import ArgumentParser
import json
from pathlib import Path
from statistics import median

from grade import common, index, read, review


def milliseconds(times, key):
    return round(times[key] / 1_000_000, 3)


def reply(row):
    intervals = row["intervals"]
    return {
        "issued_frame": row["frame"],
        "round_trip_ms": row["relay_ms"],
        "prepare_ms": milliseconds(intervals, "prepare_ns"),
        "to_player_ms": milliseconds(intervals, "ready_to_agent_ns"),
        "player_wall_ms": milliseconds(intervals, "agent_ns"),
        "player_cpu_ms": milliseconds(row, "agent_thread_cpu_ns"),
        "to_organizer_ms": milliseconds(intervals, "agent_to_return_ns"),
    }


def compare(original, repeats, study):
    previous = read(original / "transfer-trial" / "practice.json")
    pairs = []
    pins = read(study / "builds.json")
    for i, order in enumerate((("release", "trial"), ("trial", "release")), 1):
        pair = {"order": list(order)}
        traces = {}
        for role in order:
            game = repeats / f"{i}-{role}"
            judged = review(game, "transfer")
            assert judged["notebook"] == pins[role]["notebook"]
            assert judged["seed"] == previous["seed"]
            times = [json.loads(line) for line in (game / "decision-timings.jsonl").read_bytes().splitlines()]
            assert len(times) == judged["replies"] and all(row["ok"] for row in times)
            traces[role] = index(game)
            controls = traces[role][1]
            last_drop = max(frame for frame, (tool, _) in controls.items() if tool == "click")
            active = [row for row in times if row["frame"] <= last_drop]
            slowest = max(times, key=lambda row: row["relay_ms"])
            pair[role] = {
                key: judged[key] for key in (
                    "notebook", "seed", "outcome", "terminal_frame", "confirmed_clicks",
                    "replies", "missing_frames", "unresolved", "organizer_errors", "errors",
                )
            }
            pair[role].update(
                slowest=reply(slowest),
                median_reply_ms=median(row["relay_ms"] for row in times),
                through_last_drop={
                    "decisions": len(active),
                    "sum_round_trips_ms": round(sum(row["relay_ms"] for row in active), 3),
                    "sum_player_cpu_ms": round(sum(row["agent_thread_cpu_ns"] for row in active) / 1_000_000, 3),
                },
                gap_replies=[reply(row) for row in times if row.get("following_gap")],
            )
        pair["actions"] = common(traces["release"][1], traces["trial"][1])
        pair["photos"] = common(traces["release"][0], traces["trial"][0])
        pairs.append(pair)
    return {"first_trial_grid": previous["decision_grid"], "pairs": pairs}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("repeats", type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.original, args.repeats, Path(__file__).resolve().parent), indent=2))
