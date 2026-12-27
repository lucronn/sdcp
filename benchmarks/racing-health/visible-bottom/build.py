"""Build a single change to the published notebook and run its installed tests."""
import json
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent


def build(parent, kit, dest):
    shared = run_path(str(HERE.parent / "late-departures/build.py"))
    return shared["build"](parent, kit, dest, study=HERE, test="test_racing_fill_row.py")


if __name__ == "__main__":
    print(json.dumps(build(*(Path(arg).resolve() for arg in sys.argv[1:])), indent=2))
