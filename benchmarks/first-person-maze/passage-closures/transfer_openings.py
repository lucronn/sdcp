"""Compare the September opening with its opponent and the five earlier cameras."""
from argparse import ArgumentParser
from pathlib import Path
import json
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from compare_openings import compare
from distant_step import journal
from survey_review import photo


def field(root, digest):
    with photo(root, digest) as original:
        return np.asarray(original.crop((200, 160, 800, 680)))


def inspect_opening(earlier, later, *, label="september"):
    opening = compare(earlier, later)
    _, _, before_moves, before = journal(earlier)
    _, _, after_moves, after = journal(later)
    differing_action = next((t for t in sorted(before_moves.keys() & after_moves.keys())
                             if before_moves[t] != after_moves[t]), None)
    # Inputs chosen on a given picture have not yet changed that picture.
    end = min(60, differing_action) if differing_action is not None else 60
    ticks = sorted(t for t in before.keys() & after.keys() if t <= end)
    first = None
    for tick in ticks:
        left = field(earlier, before[tick])
        right = field(later, after[tick])
        changed = int(np.any(left != right, axis=2).sum())
        if changed:
            first = {"seconds": tick / 20, "changed_pixels": changed,
                     "earlier_jpeg": before[tick], label + "_jpeg": after[tick]}
            break
    return {"opening_wall_edge": opening, "playfield_pixels": 600 * 520,
            "matched_control_window_end_s": ticks[-1] / 20, "available_picture_pairs": len(ticks),
            "first_playfield_difference": first}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("earlier_cameras", type=Path)
    cli.add_argument("september_release", type=Path)
    cli.add_argument("september_trial", type=Path)
    args = cli.parse_args()
    roots = {name: args.earlier_cameras / key for name, key in
             (("December", "a"), ("February", "b"), ("April", "c"), ("May", "k"), ("July", "m"))}
    roots["September trial"] = args.september_trial
    print(json.dumps({name: inspect_opening(root, args.september_release)
                      for name, root in roots.items()}, indent=2))
