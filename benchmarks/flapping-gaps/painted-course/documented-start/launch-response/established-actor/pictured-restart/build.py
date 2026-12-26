"""Replace only the flight policy and its regression tests in the selected participant."""
from pathlib import Path
from runpy import run_path
import json
import sys

HERE = Path(__file__).resolve().parent
WINDOW = HERE.parents[4] / "court-and-opening/flap-window"


def build(parent, kit, output):
    return run_path(str(WINDOW / "build.py"))["build"](
        parent, kit, output, base=HERE.parent,
        updates={HERE / "flap_flight.py": "flap_flight.py",
                 HERE / "test_flap_title.py": "tests/test_flap_title.py"})


if __name__ == "__main__":
    print(json.dumps(build(*map(Path, sys.argv[1:])), indent=2))
