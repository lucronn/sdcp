"""Measure close marks outside the current steering sector on the six original games."""

from argparse import ArgumentParser
import json
from math import hypot
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from analyze import photo, turns, steering
from ship_returns import analyze, acknowledged
from pack import GAMES


def measure(game):
    from agent import (
        game_frame,
        player_ship,
        white_pixels,
        wing_pixels,
        flight_nearby_marks,
        flight_sector_clearance,
    )

    drops = {v["first"]["frame"] for v in analyze(game)["events"]}
    rows = turns(game)
    eligible = events = all_pre = marked_pre = 0
    covered = set()
    example = None
    for a, b in zip(rows, rows[1:]):
        keys = steering(a)
        if not keys or a.get("menu") or not acknowledged(a, b):
            continue
        image, _ = game_frame(photo(game / "decision-pictures", a["image_sha256"]))
        bands = image.split()
        ship = player_ship(*bands, white_pixels(*bands))
        if ship is None:
            continue
        eligible += 1
        upcoming = drops.intersection((a["frame"] + 4, a["frame"] + 8))
        all_pre += bool(upcoming)
        marks = flight_nearby_marks(bands[0], wing_pixels(*bands), bands[2], ship)
        dx = int("d" in keys) - int("a" in keys)
        dy = int("s" in keys) - int("w" in keys)
        ahead = flight_sector_clearance(marks, dx, dy)
        if ahead < 30 or not marks:
            continue
        closest = min(marks, key=lambda xy: hypot(*xy))
        close = hypot(*closest)
        if close > 15:
            continue
        events += 1
        marked_pre += bool(upcoming)
        covered.update(upcoming)
        if upcoming and example is None:
            example = {
                "frame": a["frame"],
                "seconds": a["seconds"],
                "jpeg": a["image_sha256"],
                "ship": list(ship),
                "keys": keys,
                "nearest_offset": list(closest),
                "nearest_distance": round(close, 2),
                "forward_distance": round(ahead, 2),
                "next_lower_count_frame": min(upcoming),
            }
    return {
        "eligible_movements": eligible,
        "eligible_with_lower_count_within_400ms": all_pre,
        "clear_ahead_close_elsewhere": events,
        "of_those_with_lower_count_within_400ms": marked_pre,
        "confirmed_losses": len(drops),
        "losses_with_this_pattern": len(covered),
        "first_example": example,
    }


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    root = cli.parse_args().root.resolve()
    sys.path.insert(0, str(root / "clearance/source"))
    print(json.dumps({game: measure(root / game) for game in GAMES}, indent=2))
