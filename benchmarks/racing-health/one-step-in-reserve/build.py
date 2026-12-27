"""Rebuild the vertical-reserve trial from the published release."""
import json
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
shared = run_path(str(HERE.parent/"late-departures/build.py"))


def build(parent, kit, dest):
    return shared["build"](parent, kit, dest, study=HERE, test="test_vertical_reserve.py")


if __name__ == "__main__":
    print(json.dumps(build(*(Path(arg).resolve() for arg in sys.argv[1:])), indent=2))
