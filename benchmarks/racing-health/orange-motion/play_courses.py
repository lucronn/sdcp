"""Play the eight registered courses with the separately frozen contest notebooks."""

import argparse
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "next-refill"))
from courses import play
from runtime import unpack

SEED_START, SEED_STEP = 91513, 547


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=("installed", "candidate"))
    parser.add_argument("sdk", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.sdk = args.sdk.resolve()
    with TemporaryDirectory() as stage:
        args.source = unpack(args.role, Path(stage), directory=HERE)
        play(args, directory=HERE, seed_start=SEED_START, seed_step=SEED_STEP)
