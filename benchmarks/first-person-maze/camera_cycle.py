"""Find an exact repeating tail in delivered decision pictures, held keys and controls."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from distant_step import journal
from survey_review import photo, command


def observation_series(game):
    packets, turns, _, _ = journal(game)
    features = []
    crops = {}
    for packet, turn in zip(packets, turns, strict=True):
        key = packet["image"]
        if key not in crops:
            with photo(game, key) as original:
                assert original.size == (1000, 760)
                # Only the maze itself. Discard the top 80 rows of the viewport containing the timer.
                view = original.convert("RGB").crop((200, 160, 800, 680))
                crops[key] = sha256(view.tobytes()).hexdigest()
        features.append((crops[key], turn["tool"], json.dumps(turn["params"], sort_keys=True),
                         json.dumps(packet["held"], sort_keys=True)))
    return turns, features


def longest_repeated_tail(turns, features):
    """Find the earliest exact cycle through the end, with two full laps and at least one minute."""
    if len(turns) != len(features):
        raise ValueError("Each delivered decision needs its picture and control")
    end = len(turns)
    if end < 300:
        return None
    # An omitted decision interrupts a run even when the pictures on either side look alike.
    first = end - 1
    while first > 0 and turns[first]["frame"] - turns[first-1]["frame"] == 4:
        first -= 1
    best = None
    for lag in range(1, (end-first)//2 + 1):
        stop = end - 1
        while stop >= first + lag and features[stop] == features[stop-lag]:
            stop -= 1
        start = stop + 1 - lag
        length = end-start
        if length >= max(300, lag*2) and (best is None or (start, lag) < best):
            best = (start, lag)
    if best is None:
        return None
    start, lag = best
    return {"seconds": lag/5, "decisions_per_lap": lag, "first_seconds": turns[start]["seconds"],
            "last_seconds": turns[-1]["seconds"], "complete_repetitions": (end-start)//lag,
            "matched_pairs": end-start-lag, "distinct_crops_per_lap": len({row[0] for row in features[start:start+lag]}),
            "first_two_frames": [turns[start]["frame"], turns[start+lag]["frame"]]}


def inspect(game):
    turns, features = observation_series(game)
    window = [i for i,t in enumerate(turns) if t["seconds"] >= turns[-1]["seconds"] - 60 + .001]
    tail_start = window[0]
    def aligned(i, distance):
        return (turns[i]["frame"] - turns[i-distance]["frame"] == 4 * distance
                and features[i] == features[i-distance])
    controls = Counter(command(turns[i]) or (turns[i]["tool"], 0) for i in window)
    result = {"analyzed_crop_xyxy": [200, 160, 800, 680], "turns": len(turns),
              "last_minute_decisions": len(window), "last_minute_distinct_crops": len({features[i][0] for i in window}),
              "last_minute_controls": [{"key": v[0], "held_frames": v[1], "count": n}
                                       for v,n in controls.items()], "period": None}
    for distance in range(1, len(window)//2 + 1):
        if not all(aligned(i, distance) for i in window[distance:]):
            continue
        start = tail_start
        while start > 0 and aligned(start-1+distance, distance):
            start -= 1
        rows = turns[start:start+distance]
        result["period"] = {
            "decisions": distance, "seconds": distance/5, "first_seconds": turns[start]["seconds"],
            "last_seconds": turns[-1]["seconds"], "complete_repetitions": (len(turns)-start)//distance,
            "matched_pairs": len(turns)-start-distance,
            "distinct_crops": len({row[0] for row in features[start:start+distance]}),
            "first_two_matching_jpegs": [turns[start]["image_sha256"], turns[start+distance]["image_sha256"]],
            "example_crop": features[start][0], "original_decisions": [
                {"seconds": t["seconds"], "frame": t["frame"], "jpeg": t["image_sha256"],
                 "move": [t["tool"], t["params"]]} for t in rows]}
        break
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("game", type=Path)
    cli.add_argument("--longest-tail", action="store_true", help="search every period that could repeat twice")
    args = cli.parse_args()
    measurement = longest_repeated_tail(*observation_series(args.game)) if args.longest_tail else inspect(args.game)
    print(json.dumps(measurement, indent=2))
