"""Find sustained exposed floor and a later acknowledged walk in original practice pictures."""
from argparse import ArgumentParser
import json
from pathlib import Path

import numpy as np
from PIL import Image

from distant_step import journal
from survey_review import command, photo, wall_height


def floor_fraction(game, digest):
    with photo(game, digest) as image:
        assert image.size == (1000, 760)
        lower_camera = image.crop((206, 381, 794, 674)).resize((147, 73), Image.Resampling.BOX)
        rgb = np.asarray(lower_camera, dtype=np.int16)
    neutral = (rgb.min(axis=2) >= 190) & (np.ptp(rgb, axis=2) <= 18)
    # Discard single bright pixels and edges. Count only 3 × 3 neutral patches.
    interior = np.logical_and.reduce([neutral[y:y+71, x:x+145] for y in range(3) for x in range(3)])
    return float(interior.mean())


def measure(game):
    packets, turns, _, frames = journal(game)
    first_floor = None
    streak = []
    previous_tick = None
    opening_fraction = None
    maximum = 0.0
    for tick, digest in sorted(frames.items()):
        fraction = floor_fraction(game, digest)
        if opening_fraction is None:
            opening_fraction = fraction
        maximum = max(maximum, fraction)
        if first_floor is None:
            if previous_tick != tick-1 or fraction < 0.01:
                streak.clear()
            if fraction >= 0.01:
                streak.append({"frame": tick, "seconds": tick/20, "jpeg": digest, "floor_fraction": fraction})
            if len(streak) == 3:
                first_floor = streak.copy()
        previous_tick = tick

    active = [i for i, turn in enumerate(turns) if turn["tool"] != "skip"]
    first_forward = witness = None
    for position, index in enumerate(active):
        movement = command(turns[index])
        if not movement or movement[0] != "w" or index+1 >= len(turns):
            continue
        start = turns[index]["frame"]
        receipt = turns[index+1]["previous"]
        if not receipt.get("ok") or receipt.get("tool") != "sequence" or receipt.get("replaced"):
            continue
        if first_forward is None:
            first_forward = {"frame": start, "seconds": start/20, "ack_frame": receipt["run_frame"], "jpeg": frames[start]}
        if witness or first_floor is None or first_floor[-1]["frame"] > start:
            continue
        following = active[position+1] if position+1 < len(active) else len(turns)-1
        end = turns[following]["frame"]
        if receipt["run_frame"] >= end or any(tick not in frames for tick in range(start, end+1)):
            continue
        if any(p["held"]["keys"] not in ([], ["w"]) for p in packets[index+1:following+1]):
            continue
        before, old_color = wall_height(game, frames[start])
        after, new_color = wall_height(game, frames[end])
        if before < 4 or after-before < 4 or np.max(np.abs(old_color-new_color)) > 12:
            continue
        if np.max(np.abs(old_color-220)) <= 35:
            continue
        witness = {"start_seconds": start/20, "finish_seconds": end/20, "held_frames": movement[1],
                   "ack_frame": receipt["run_frame"], "before_jpeg": frames[start], "after_jpeg": frames[end],
                   "before_height": before, "after_height": after}
    return {"opening_floor_fraction": opening_fraction, "maximum_floor_fraction": maximum,
            "first_three_floor_pictures": first_floor, "first_accepted_forward": first_forward,
            "first_photographed_approach_after_floor": witness, "non_wait_controls": len(active), "turns": len(turns)}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("game", type=Path)
    cli.add_argument("--check", type=Path)
    args = cli.parse_args()
    result = measure(args.game)
    if args.check:
        assert result == json.loads(args.check.read_bytes())
        print("Original photos and receipts reproduce the floor and movement check.")
    else:
        print(json.dumps(result, indent=2))
