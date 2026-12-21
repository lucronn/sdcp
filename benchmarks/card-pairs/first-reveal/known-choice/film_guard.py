"""Compare the guarded notebook with the release on the same game clocks."""

import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--first", type=Path, default=HERE.parent)
    parser.add_argument("--render", action="store_true")
    args = parser.parse_args()
    first = args.first.resolve()
    sys.path.insert(0, str(first))
    from film import film

    def sources(name):
        role, board = name.split("-")
        parent = (first if board == "a" else HERE) / ("parent-" + board)
        return (
            (parent, None)
            if role == "parent"
            else (HERE / name, parent / "capture.tar.gz")
        )

    film(
        args.render,
        movie=HERE / "remembered-cards.mp4",
        source_for=sources,
        trial_title="Wait for a familiar face",
        highlighted_choice=("a", 6, "Choosing the remembered truck"),
    )
