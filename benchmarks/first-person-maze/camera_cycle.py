"""Find an exact repeating tail in delivered decision pictures, held keys and controls."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from distant_step import journal
from survey_review import photo, command


def inspect(game):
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
    args = cli.parse_args()
    print(json.dumps(inspect(args.game), indent=2))
