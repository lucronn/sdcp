"""Rebuild the trial from the public selected source and run its installed tests."""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
PACKAGE = BENCH / "racing-health/racing-side-clearance/release_package.py"

if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("parent_source", "organizer", "output"):
        parser.add_argument(name, type=lambda s:Path(s).resolve())
    args = parser.parse_args()
    sys.path.insert(0, str(PACKAGE.parent))
    print(run_path(str(PACKAGE))["package"](args.parent_source, args.organizer, args.output,
          study=HERE, test_pattern="test_tile_arrows.py"))
