"""Build the four registered anonymous practice registries from the organizer ZIP."""

import argparse
from pathlib import Path
import sys

from score import CASES, HERE

sys.path.insert(0, str(HERE.parent / "block-court"))
from prepare_kits import configure, prepare


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("competition_zip", type=Path)
    cli.add_argument("destination", type=Path)
    args = cli.parse_args()
    args.destination.mkdir()
    original = args.destination / "A"
    prepare(args.competition_zip, original)
    for layout in ("B", "C", "D"):
        viewport, _, _ = CASES[layout]
        configure(original, args.destination / layout, viewport)
