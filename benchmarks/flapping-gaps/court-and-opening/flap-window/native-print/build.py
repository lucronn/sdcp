"""Rebuild the participant that rereads stationary terminal text at native resolution."""
from pathlib import Path
from runpy import run_path
import json
import sys

HERE = Path(__file__).resolve().parent


def build(parent, kit, output):
    pack = run_path(str(HERE.parent / "build.py"))["build"]
    return pack(parent, kit, output, base=HERE.parent,
                updates={HERE / "flap_flight.py": "flap_flight.py",
                         HERE / "test_native_retry.py": "tests/test_native_retry.py"})


if __name__ == "__main__":
    print(json.dumps(build(*map(Path, sys.argv[1:])), indent=2))
