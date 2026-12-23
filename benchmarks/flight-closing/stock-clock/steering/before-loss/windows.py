"""Count photographed steering opportunities before confirmed losses in two earlier flights."""

import argparse
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from analyze import turns
from balances import photo
from ship_returns import acknowledged, analyze, steering


def windows(game):
    from agent import game_frame, player_ship, white_pixels

    rows = {row["frame"]: row for row in turns(game)}
    counts = Counter()
    events = []
    for event in analyze(game)["events"]:
        earlier = []
        for distance in range(1, 7):
            frame = event["first"]["frame"] - 4 * distance
            row = rows.get(frame)
            if row is None or row.get("menu") or row.get("ships") != event["before"]["ships"]:
                break
            keys = steering(row)
            if not keys or not acknowledged(row, rows[frame + 4]):
                break
            img, _ = game_frame(photo(game / "decision-pictures", row["image_sha256"]))
            bands = img.split()
            hull = player_ship(*bands, white_pixels(*bands))
            if hull is None:
                break
            earlier.append({"frame": frame, "jpeg": row["image_sha256"], "keys": keys, "center": hull})
            counts[distance] += 1
        events.append({"first_lower_frame": event["first"]["frame"], "earlier": earlier})
    return {"losses": len(events), "consecutive_decisions": dict(sorted(counts.items())), "events": events}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("stock_ten_minutes", type=Path)
    parser.add_argument("course_b_two_minutes", type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(args.source.resolve()))
    print(json.dumps({"stock": windows(args.stock_ten_minutes), "course_b": windows(args.course_b_two_minutes)}, indent=2))
