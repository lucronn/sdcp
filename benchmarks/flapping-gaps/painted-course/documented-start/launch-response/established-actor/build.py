"""Install the corroborated-opening policy in the pinned first-flap participant."""
from pathlib import Path
from runpy import run_path
import json
import sys

HERE=Path(__file__).resolve().parent
WINDOW=HERE.parents[3]/"court-and-opening/flap-window"


def build(parent,sdk,out):
    return run_path(str(WINDOW/"build.py"))["build"](parent,sdk,out,base=HERE.parent,updates={
        HERE/"flap_flight.py":"flap_flight.py",HERE/"test_known_actor.py":"tests/test_known_actor.py"})


if __name__=="__main__":
    print(json.dumps(build(*map(Path,sys.argv[1:])),indent=2))
