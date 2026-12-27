"""Rebuild the selected notebook with the revised color reader and its tests."""
from pathlib import Path
from runpy import run_path
import json
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "opening-label"


def build(parent, kit, output):
    builder = HERE.parents[1] / "flapping-gaps/court-and-opening/flap-window/build.py"
    return run_path(str(builder))["build"](parent, kit, output, base=BASE, updates={
        HERE / "odd_color.py": "odd_color.py",
        HERE / "test_faint_colors.py": "tests/test_faint_colors.py",
    })


if __name__ == "__main__":
    print(json.dumps(build(*(Path(a).resolve() for a in sys.argv[1:])), indent=2))
