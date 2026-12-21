"""Check both pixel positions bracketing the measured center of a printed icon."""

import argparse
import json
import sys
from itertools import product
from math import ceil, floor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PLAYING = HERE.parent / "deck-choice/playing"
sys.path.insert(0, str(PLAYING))
from pictured_matches import printed_icons, same_icons, score


def aligned_icons(a, b, center_native):
    if printed_icons(a, b, center_native):
        return True
    if not center_native:
        return False
    ink = [np.argwhere(patch.min(axis=2) > 220) for patch in (a, b)]
    if any(not len(points) for points in ink):
        return False
    dy, dx = ink[1].mean(axis=0) - ink[0].mean(axis=0)
    if max(abs(dx), abs(dy)) > 2:
        return False
    h, w = a.shape[:2]
    return any(
        same_icons(a[2:-2, 2:-2], b[2+y:h-2+y, 2+x:w-2+x])
        for y, x in product({floor(dy), ceil(dy)}, {floor(dx), ceil(dx)})
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("--save", type=Path)
    args = cli.parse_args()
    print(json.dumps(score(args.archive, args.save, True, True, icons=aligned_icons), indent=2))
