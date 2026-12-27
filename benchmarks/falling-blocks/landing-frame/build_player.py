"""Rebuild the practice candidate from the selected notebook source."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
SELECTED = HERE.parent / "cleared-entry"


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def build(archive, kit, output):
    if digest(archive) != read(SELECTED / "package.json")["source"]:
        raise ValueError("Unexpected parent source")
    package = run_path(str(BENCH / "flapping-gaps/court-and-opening/flap-window/build.py"))["build"]
    with TemporaryDirectory() as temp:
        folder = Path(temp)
        with tarfile.open(archive) as files:
            files.extract("falling_blocks.py", folder, filter="data")
        subprocess.run(["git", "apply", HERE / "landing.patch"], cwd=folder, check=True)
        return package(archive, kit, output, base=SELECTED, updates={
            folder / "falling_blocks.py": "falling_blocks.py",
            HERE / "test_landing_frame.py": "tests/test_landing_frame.py",
        })


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("archive", "kit", "output"):
        parser.add_argument(name, type=lambda p: Path(p).resolve())
    print(json.dumps(build(**vars(parser.parse_args())), indent=2))
