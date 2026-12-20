"""Join the original organizer clocks to the new collection measurements."""

from collections import Counter
import gzip
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
FINISH = HERE.parents[1] / "pictured-toggle-puzzle/tile-diagrams/finish"
sys.path.insert(0, str(HERE / "source"))
from practice_gc_report import characterize, indexed, interval_totals, key, ms

sys.path.insert(0, str(FINISH))
from qualification import ordinary


def packed(folder, name):
    return json.loads(gzip.decompress((folder / name).read_bytes()))


def host(name):
    folder = HERE / name
    baseline = FINISH / (name + "-selected")
    current, old = (ordinary(path, "selected") for path in (folder, baseline))
    sequence = [
        json.loads(line)
        for line in gzip.decompress(
            (folder / "decision-gc.jsonl.gz").read_bytes()
        ).splitlines()
    ]
    events = indexed(sequence)
    clocks, before_clocks = (packed(f, "clocks.json.gz") for f in (folder, baseline))
    circuits, before = (packed(f, "circuit.json.gz") for f in (folder, baseline))
    assert circuits["date"] == before["date"] and circuits["order"] == before["order"]
    assert (
        circuits["notebook"] == before["notebook"]
        and circuits["agent"] == before["agent"]
    )
    games = {}
    focal = None
    gaps = []
    for game in circuits["order"]:
        archive = circuits["games"][game]
        previous = {r["frame"]: r for r in before["games"][game]["turns"]}
        previous_clocks = {t["frame"]: t for t in before_clocks[game]}
        assert archive["receipt"]["seed"] == before["games"][game]["receipt"]["seed"]
        generations = Counter()
        collected_calls = same_pictures = same_controls = 0
        peak_wall = total_wall = total_cpu = majority_wall = 0
        peak_reading = None
        for turn, timing in zip(archive["turns"], clocks[game], strict=True):
            event = events.pop(key(timing["agent_clock"]))
            wall, cpu = interval_totals(event, timing)
            assert event["frame"] == turn["frame"]
            if event["intervals"]:
                collected_calls += 1
                generations.update(s["generation"] for s in event["intervals"])
                total_wall += wall
                total_cpu += cpu
                majority_wall += 2 * wall > timing["agent_wall_ns"]
                if wall > peak_wall:
                    peak_wall = wall
                    peak_reading = {"frame": turn["frame"], **characterize(timing, event)}
            other = previous.get(turn["frame"])
            same = other is not None and other["image_sha256"] == turn["image_sha256"]
            same_pictures += same
            action = [turn["tool"], turn["params"]]
            equal = same and action == [other["tool"], other["params"]]
            same_controls += equal
            if "following_gap" in timing:
                gaps.append(
                    {
                        "game": game,
                        "frame": turn["frame"],
                        "missing": timing["following_gap"]["count"],
                        **characterize(timing, event),
                    }
                )
            if game == "blarglike" and turn["frame"] == 512:
                old_clock = previous_clocks[512]
                focal = {
                    "same_picture": same,
                    "same_action_on_same_picture": equal,
                    "picture_sha256": turn["image_sha256"],
                    "action": action,
                    "prior_round_trip_ms": old_clock["relay_ms"],
                    "prior_callback_ms": ms(old_clock["agent_wall_ns"]),
                    "prior_callback_cpu_ms": ms(old_clock["agent_thread_cpu_ns"]),
                    "prior_missing_after": old_clock.get("following_gap", {}).get(
                        "count", 0
                    ),
                    "missing_after": timing.get("following_gap", {}).get("count", 0),
                    **characterize(timing, event),
                }
        now, then = current["games"][game], old["games"][game]
        games[game] = {
            "prior_turns": then["delivered"],
            "turns": now["delivered"],
            "same_pictures": same_pictures,
            "same_controls_on_same_pictures": same_controls,
            "prior_value": then["value"],
            "value": now["value"],
            "unit": now["unit"],
            "lower_bound": now["lower_bound"],
            "missing": now["missing"],
            "calls_with_collections": collected_calls,
            "collections_by_generation": dict(sorted(generations.items())),
            "total_collection_wall_ms": ms(total_wall),
            "total_collection_cpu_ms": ms(total_cpu),
            "calls_with_collection_majority_of_wall": majority_wall,
            "largest_collection_decision": peak_reading,
        }
    if events:
        raise ValueError("Collection records left over after all organizer episodes")
    assert (
        sum(d["turns"] for d in games.values()) == len(sequence) == current["delivered"]
    )
    return {
        "notebook": circuits["notebook"],
        "decisions": len(sequence),
        "clean": current["clean"],
        "games": games,
        "maze_frame_512": focal,
        "before_observation_gap": gaps,
    }


if __name__ == "__main__":
    print(json.dumps({name: host(name) for name in ("mac", "linux")}, indent=2))
