"""Play each frozen notebook on the registered, independent practice courses."""
from pathlib import Path
import sys
from runpy import run_path

HERE = Path(__file__).resolve().parent

SEEDS = {"crash": 1758902611, "stock": None, "a": 1384960287, "b": 3097146651, "starters": None}


def play(root, case, role):
    build = run_path(str(HERE/"build.py"))["build"]
    sys.path.insert(0, str(HERE.parent/"queued-refill"))
    from full_course import native
    circuit = "starters" if case == "starters" else "stock"
    native(root, circuit, role, trial_builder=build, trial_dir=HERE, course_seed=SEEDS[case])


if __name__ == "__main__":
    play(Path(sys.argv[1]).resolve(), sys.argv[2], sys.argv[3])
