"""Play the organizer's published Cavebots with an exact notebook and practice runner."""

import argparse
import sys
from pathlib import Path

if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("project", "organizer", "notebook", "output"):
        cli.add_argument(key, type=lambda s: Path(s).resolve())
    cli.add_argument("day")
    args = cli.parse_args()
    sys.path.insert(0, str(args.project))
    from practice_notebook import official_dataset

    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "unfamiliar-paddle"))
    from play import play

    with official_dataset(args.organizer) as sdk:
        play(
            args.project,
            sdk,
            args.notebook,
            args.output,
            "cavebots",
            2,
            args.day,
            published=True,
        )
