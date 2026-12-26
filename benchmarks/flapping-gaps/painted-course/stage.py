"""Stage an unmodified offline game alongside the ordinary practice organizer."""
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
REPO = "priyanshuggvcs-commits/flappy-bird"
REVISION = "0fbe054cdcddb277c42f798964fec0c43a8eb798"
FILES = ("index.html", "game.js", "style.css", "README.md", "LICENSE")


def stage(sdk, output, width, height):
    source = run_path(str(HERE.parent / "prepare.py"))
    source["COURSES"]["painted"] = (
        REPO, REVISION, FILES,
        "Press Space to start. Press Space to flap. Press Space to restart after game over."
    )
    source["prepare"]("painted", sdk, output, width, height)


if __name__ == "__main__":
    stage(Path(sys.argv[1]), Path(sys.argv[2]), *map(int, sys.argv[3:]))
