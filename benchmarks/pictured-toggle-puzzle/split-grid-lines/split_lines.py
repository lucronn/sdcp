"""Build the one-module change from the exact previously tested notebook."""
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "animated-flips"
builder = runpy.run_path(str(PREVIOUS / "build.py"))


def module_source():
    return builder["apply_module_patch"](builder["new_module"](), HERE / "split-line.patch")


def build(before, output):
    previous = json.loads((PREVIOUS / "identity.json").read_bytes())
    return builder["build_child"](before, output, previous, HERE / "split-line.patch")


if __name__ == "__main__":
    print(json.dumps(build(*map(Path, sys.argv[1:])), indent=2))
