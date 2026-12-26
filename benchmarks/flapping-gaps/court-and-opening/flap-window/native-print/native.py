"""Play frozen notebooks before and after the native-size restart check."""
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent

if __name__ == "__main__":
    shared = run_path(str(HERE.parent / "native.py"))
    build = run_path(str(HERE / "build.py"))["build"]
    shared["native"](Path(sys.argv[1]).resolve(), parent_study=HERE.parent,
                     trial_study=HERE, release="measured-flap-window", builder=build)
