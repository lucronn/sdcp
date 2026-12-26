"""Build the frozen rectangular-board trial and run all its installed tests."""
from argparse import ArgumentParser
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "racing-health/racing-side-clearance"))
from release_package import package

if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source_archive", "organizer", "output"):
        cli.add_argument(name, type=lambda s: Path(s).resolve())
    args = cli.parse_args()
    print(package(args.source_archive, args.organizer, args.output, study=HERE, test_pattern="test_rectangular_tiles.py"))
