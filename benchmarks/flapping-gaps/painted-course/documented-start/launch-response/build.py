"""Install the revised camera policy in the pinned shared-start notebook and run its tests."""
from pathlib import Path
from runpy import run_path
import json
import sys

HERE = Path(__file__).resolve().parent
WINDOW = HERE.parents[2]/"court-and-opening/flap-window"


def build(parent, kit, output):
    return run_path(str(WINDOW/"build.py"))["build"](parent, kit, output, base=HERE.parent,
        updates={HERE/"flap_flight.py":"flap_flight.py",
                 HERE/"test_launch_response.py":"tests/test_launch_response.py"})


if __name__ == "__main__":
    print(json.dumps(build(*map(Path,sys.argv[1:])),indent=2))
