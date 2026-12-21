"""Render or check the two released players' Linux games against their original cameras."""

import argparse
from pathlib import Path

from score import HERE, sources
from film import film

if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("captures", type=Path)
    cli.add_argument("--render", action="store_true")
    args = cli.parse_args()
    film(
        args.render,
        movie=HERE / "linux-shuffles.mp4",
        source_for=lambda name: sources(args.captures, name),
        parent_title="Previous release",
        trial_title="Current release",
    )
