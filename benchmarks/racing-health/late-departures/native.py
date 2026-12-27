"""Run the registered ten-minute roads and starter controls with a pinned entrant."""
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
SEEDS = {"a": 1758902611, "b": 2861315079, "stock": None, "starters": None}


def play(root, case, role):
    builder = run_path(str(HERE/"build.py"))["build"]
    sys.path.insert(0, str(HERE.parent/"queued-refill"))
    from full_course import native

    circuit = "starters" if case == "starters" else "stock"
    native(root, circuit, role, trial_builder=builder, trial_dir=HERE, course_seed=SEEDS[case])


if __name__ == "__main__":
    play(Path(sys.argv[1]).resolve(), sys.argv[2], sys.argv[3])
