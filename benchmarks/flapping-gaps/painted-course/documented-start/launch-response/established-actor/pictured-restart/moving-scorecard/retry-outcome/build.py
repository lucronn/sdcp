"""Build the closely spaced word reader and receipt-based repeat from the split-word notebook."""
from pathlib import Path
from runpy import run_path
import json
import sys

HERE=Path(__file__).resolve().parent
CLOSE=HERE.parent/"closer-words"
WINDOW=HERE.parents[6]/"court-and-opening/flap-window"


def build(parent,kit,output):
    return run_path(str(WINDOW/"build.py"))["build"](parent,kit,output,base=HERE.parent,updates={
        HERE/"flap_flight.py":"flap_flight.py",CLOSE/"test_heading_space.py":"tests/test_heading_space.py",
        CLOSE/"narrow-flight-print.png":"tests/fixtures/narrow-flight-print.png",
        HERE/"test_confirmed_retry.py":"tests/test_confirmed_retry.py"})


if __name__=="__main__":
    print(json.dumps(build(*map(Path,sys.argv[1:])),indent=2))
