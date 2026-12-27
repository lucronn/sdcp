"""Test the observed inter-word space on the frozen scorecard reader."""
from pathlib import Path
from runpy import run_path
import json
import sys

HERE=Path(__file__).resolve().parent
WINDOW=HERE.parents[6]/"court-and-opening/flap-window"


def build(parent,kit,output):
    return run_path(str(WINDOW/"build.py"))["build"](parent,kit,output,base=HERE.parent,updates={
        HERE/"flap_flight.py":"flap_flight.py",HERE/"test_heading_space.py":"tests/test_heading_space.py",
        HERE/"narrow-flight-print.png":"tests/fixtures/narrow-flight-print.png"})


if __name__=="__main__":
    print(json.dumps(build(*map(Path,sys.argv[1:])),indent=2))
