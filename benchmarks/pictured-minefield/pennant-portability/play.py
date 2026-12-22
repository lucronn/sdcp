"""Run calibration F or a fresh registered Linux comparison."""
import argparse
import hashlib
import json
import subprocess
import tarfile
from tempfile import TemporaryDirectory
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "pennant"))
from pair import run

DATES = dict(f="2027-02-11", j="2027-02-19", k="2027-02-21", l="2027-02-23", m="2027-02-25")
FRESH = ("j", "k", "l", "m")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("board", choices=DATES)
    cli.add_argument("root", type=Path)
    cli.add_argument("--study", choices=("panel","package"), default="panel")
    args = cli.parse_args()
    order = ("release", "trial") if args.board in ("j", "l") else ("trial", "release")
    if args.board == "f":
        order = ("trial",)
    with TemporaryDirectory() as temp:
        trial_book = None
        if args.study == "package":
            assert args.board == "f"
            package = HERE / "practice-source.tar.gz"
            pins = json.loads((HERE / "package.json").read_bytes())
            assert hashlib.sha256(package.read_bytes()).hexdigest() == pins["source_sha256"]
            with tarfile.open(package) as archive:
                archive.extractall(temp, filter="data")
            trial_book = Path(temp) / "rebuilt.ipynb"
            subprocess.run([sys.executable, "build_submission.py", trial_book], cwd=temp, check=True)
            assert hashlib.sha256(trial_book.read_bytes()).hexdigest() == pins["sha256"]
        run(args.board, args.root.resolve(), study=HERE, schedule=DATES, order=order, trial_book=trial_book)
