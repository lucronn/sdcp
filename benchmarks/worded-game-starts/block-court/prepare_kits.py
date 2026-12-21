"""Prepare the four anonymous local registries for the pinned Tetris comparison."""

import argparse
import json
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from prepare import prepare


def configure(original, destination, viewport):
    destination.mkdir()
    # The organizer resolves its registry relative to the real package path.
    # Give each registry its own package directory. Game assets can be shared.
    for package in ("gga", "kaggle_evaluation"):
        shutil.copytree(
            original / package,
            destination / package,
            ignore=shutil.ignore_patterns("__pycache__"),
        )
    (destination / "assets").symlink_to(
        (original / "assets").resolve(), target_is_directory=True
    )
    shutil.copy2(original / "source.json", destination / "source.json")
    games = json.loads((original / "games.json").read_bytes())
    games["default_viewport"] = viewport
    (destination / "games.json").write_text(json.dumps(games, indent=2) + "\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("competition_zip", type=Path)
    cli.add_argument("new_directory", type=Path)
    args = cli.parse_args()
    args.new_directory.mkdir()
    original = args.new_directory / "A"
    prepare(args.competition_zip, original)
    cameras = json.loads((HERE / "cameras.json").read_bytes())
    for key in ("B", "C", "D"):
        configure(original, args.new_directory / key, cameras[key]["viewport"])
