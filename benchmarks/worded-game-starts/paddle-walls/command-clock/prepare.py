"""Create all five anonymous practice registries from the organizer ZIP."""

import argparse
from pathlib import Path
import sys

from compare import E, PREVIOUS

sys.path.insert(0, str(PREVIOUS.parent / "block-court"))
from prepare_kits import configure, prepare
from score import CASES


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("organizer_zip", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    args.destination.mkdir()
    entry = args.destination / "A"
    prepare(args.organizer_zip, entry)
    for layout, (viewport, _, _) in {**CASES, "E": E}.items():
        if layout != "A":
            configure(entry, args.destination / layout, viewport)
