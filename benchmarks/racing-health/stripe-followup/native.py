"""Rebuild the two frozen entrants and run one of five full-length races."""
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
STRIPE = HERE.parent / "late-departures"
FRESH = {
    key: int.from_bytes(sha256(f"sdcp:green-stripe:2026-12-27:{i}".encode()).digest()[:4], "big")
    for i, key in enumerate("abcd", 1)
}
SEEDS = {"repeat": 1384960287, **FRESH}


def play(root, case, role):
    builder = run_path(str(STRIPE / "build.py"))["build"]
    sys.path.insert(0, str(HERE.parent / "queued-refill"))
    from full_course import native

    native(root, "stock", role, trial_builder=builder, trial_dir=STRIPE, course_seed=SEEDS[case])


if __name__ == "__main__":
    play(Path(sys.argv[1]).resolve(), sys.argv[2], sys.argv[3])
