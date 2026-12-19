"""Run a dated, instrumented ordinary practice with the frozen score-strip participant."""
import argparse
from datetime import date
from hashlib import sha256
import sys
from pathlib import Path
from types import SimpleNamespace

PARTICIPANT = "b99254bca7e418fb4681502e94a8a89c97f2551b00c9900d5b71663cf2e0ac4c"

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("project", "official", "notebook", "output"):
        parser.add_argument(arg, type=lambda s: Path(s).resolve())
    parser.add_argument("order", choices=("alone", "fourth"))
    args = parser.parse_args()
    assert sha256(args.notebook.read_bytes()).hexdigest() == PARTICIPANT
    sys.path[:0] = [str(args.project), str(args.official)]
    from practice_notebook import practice
    practice(SimpleNamespace(notebook=args.notebook, output=args.output, games=(
        "all" if args.order == "fourth" else "asteroid_capitalist"), minutes=.5,
        practice_date=date(2026, 7, 23), profile_decisions=True,
        hash_frames=True, reuse_tool_catalog=True), args.official)
