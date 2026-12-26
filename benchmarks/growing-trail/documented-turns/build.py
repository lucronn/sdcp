"""Rebuild the frozen notebook from the selected contest source and run the installed suite."""
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
PARENT = BENCH / "crate-pushing/walking-cost/alternate-pushes/startup"

if __name__ == "__main__":
    build = run_path(str(BENCH / "worded-game-starts/direction-bindings/build.py"))["build"]
    print(build(*(Path(arg).resolve() for arg in sys.argv[1:]), parent=PARENT, study=HERE,
                patch_name="steering.patch", test_name="test_trail_legend.py"))
