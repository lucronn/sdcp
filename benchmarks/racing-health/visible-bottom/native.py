"""Run one registered course with the same practice reader for both participants."""
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
FRESH = {
    case: int.from_bytes(sha256(f"sdcp:visible-bottom:2026-12-27:{i}".encode()).digest()[:4], "big")
    for i, case in enumerate("abc", 1)
}
SEEDS = {"crash": 1758902611, "stock": None, **FRESH, "starters": None}


def play(root, case, role):
    build = run_path(str(HERE / "build.py"))["build"]
    prepare = run_path(str(HERE.parent / "stripe-followup/live_check.py"))["prepare_reader"]
    sys.path.insert(0, str(HERE.parent / "queued-refill"))
    from full_course import native

    circuit = "starters" if case == "starters" else "stock"
    native(root, circuit, role, trial_builder=build, trial_dir=HERE,
           course_seed=SEEDS[case], prepare_reader=prepare)


if __name__ == "__main__":
    play(Path(sys.argv[1]).resolve(), sys.argv[2], sys.argv[3])
