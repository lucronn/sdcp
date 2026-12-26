"""Build the experimental participant from the selected shared-reader source."""
import json
from pathlib import Path
from runpy import run_path
import sys


HERE = Path(__file__).resolve().parent
FLAP_WINDOW = HERE.parent / "court-and-opening" / "flap-window"


def build(parent, kit, output):
    package = run_path(str(FLAP_WINDOW / "build.py"))["build"]
    return package(parent, kit, output, base=FLAP_WINDOW / "native-print/shared-reader",
                   updates={HERE / "flap_flight.py": "flap_flight.py",
                            HERE / "test_measured_fall.py": "tests/test_measured_fall.py"})


if __name__ == "__main__":
    print(json.dumps(build(*map(Path, sys.argv[1:])), indent=2))
