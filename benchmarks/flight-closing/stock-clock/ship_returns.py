"""Check the player's visible position and steering when the photographed ship count falls."""

from argparse import ArgumentParser
from functools import lru_cache
import json
from pathlib import Path
import sys

from balances import photo


def steering(row):
    params = row["params"]
    pressed = list(params.get("keys", []))
    if "key" in params:
        pressed.append(params["key"])
    for step in params.get("steps", []):
        pressed.extend(step.get("keys", []))
    return sorted(set(pressed) & {"w", "a", "s", "d", "ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight"})


def acknowledged(row, following):
    receipt = following["previous"]
    return bool(
        receipt.get("ok") and receipt.get("tool") == row["tool"]
        and not any(receipt.get(key) for key in ("dropped", "replaced", "notice", "error"))
        and row["frame"] < receipt.get("run_frame", -1)
        <= receipt.get("received_frame", -1) <= following["frame"]
    )


def analyze(game):
    from agent import game_frame, player_ship, white_pixels
    from practice_hud import pictured_panel, read_panel

    rows = [json.loads(line) for line in (game / "turns.jsonl").read_bytes().splitlines()]
    photos = game / "decision-pictures"

    @lru_cache(maxsize=192)
    def picture(index):
        row = rows[index]
        jpeg = photo(photos, row["image_sha256"])
        panel = read_panel(pictured_panel(jpeg))
        assert panel.get("ships") == row.get("ships")
        image, _ = game_frame(jpeg)
        bands = image.split()
        return player_ship(*bands, white_pixels(*bands)), panel.get("ships")

    def sample(index):
        row = rows[index]
        center, ships = picture(index)
        return {
            "frame": row["frame"], "seconds": row["seconds"], "ships": ships, "center": center,
            "movement": steering(row), "acknowledged": index + 1 < len(rows) and acknowledged(row, rows[index + 1]),
            "jpeg": row["image_sha256"],
        }

    events = []
    for index in range(2, len(rows) - 1):
        four = rows[index - 2:index + 2]
        counts = [row.get("ships") for row in four]
        if any(type(value) is not int for value in counts) or any(row.get("menu") for row in four):
            continue
        if counts[0] != counts[1] or counts[2] != counts[3] or counts[2] + 1 != counts[1]:
            continue
        if any(b["frame"] - a["frame"] != 4 for a, b in zip(four, four[1:])):
            continue
        before, first, second = (sample(i) for i in (index - 1, index, index + 1))
        assert picture(index - 2)[1] == before["ships"]
        recovered = None
        for j in range(index, len(rows) - 1):
            pair = rows[j:j + 2]
            if any(row.get("menu") or row.get("ships") not in (None, counts[2]) for row in pair):
                break
            if pair[1]["frame"] - pair[0]["frame"] != 4:
                break
            if picture(j)[0] is not None and picture(j + 1)[0] is not None:
                recovered = sample(j)
                break
        events.append({"before": before, "first": first, "second": second, "two_visible_again": recovered})

    absent = [event for event in events if event["first"]["center"] is None]
    directed = [event for event in absent if event["first"]["acknowledged"] and event["first"]["movement"]]
    delays = sorted(event["two_visible_again"]["frame"] - event["first"]["frame"]
                    for event in events if event["two_visible_again"] is not None)
    return {
        "decisions": len(rows), "confirmed_single_count_drops": len(events),
        "no_hull_at_first_lower_count": len(absent),
        "no_hull_at_both_lower_counts": sum(event["second"]["center"] is None for event in absent),
        "acknowledged_movement_at_first_absent_hull": len(directed),
        "returns_seen_twice": len(delays), "return_delays_in_frames": delays, "events": events,
    }


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("game", type=Path)
    args = cli.parse_args()
    sys.path.insert(0, str(args.source.resolve()))
    print(json.dumps(analyze(args.game), indent=2))
