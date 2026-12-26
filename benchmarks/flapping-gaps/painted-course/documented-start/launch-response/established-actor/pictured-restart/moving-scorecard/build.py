"""Build the split-word scorecard experiment from the returning-title release."""
from pathlib import Path
from runpy import run_path
import json
import sys

HERE = Path(__file__).resolve().parent
WINDOW = HERE.parents[5] / "court-and-opening/flap-window"


def build(parent, kit, output):
    return run_path(str(WINDOW / "build.py"))["build"](parent,kit,output,base=HERE.parent,updates={
        HERE/"flap_flight.py":"flap_flight.py", HERE/"test_colored_flight_end.py":"tests/test_colored_flight_end.py",
        HERE/"colored-score-heading.png":"tests/fixtures/colored-score-heading.png"})


if __name__ == "__main__":
    print(json.dumps(build(*map(Path,sys.argv[1:])),indent=2))
