"""Build the grid-search revision from the selected contest source."""
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
BINDINGS = HERE.parents[1] / "worded-game-starts/direction-bindings"

if __name__ == "__main__":
    build = run_path(str(BINDINGS / "build.py"))["build"]
    print(build(*(Path(arg).resolve() for arg in sys.argv[1:]), parent=BINDINGS / "sentences",
                study=HERE, patch_name="grid.patch", test_name="test_repeated_grid_search.py"))
