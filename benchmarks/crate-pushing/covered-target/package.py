"""Build the candidate from the published warehouse notebook source and run its installed suite."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
LIB = HERE.parents[1] / "racing-health/racing-side-clearance"
sys.path.insert(0, str(LIB))
from release_package import pack_staged


def build(source, sdk, destination):
    pins = json.loads((HERE / "builds.json").read_bytes())
    assert sha256(source.read_bytes()).hexdigest() == pins["parent"]["source"]
    destination.mkdir(parents=True)
    staged = destination / "staged"
    with tarfile.open(source) as archive:
        archive.extractall(staged, filter="data")
    subprocess.run(["patch", "-p1", "-i", HERE / "player.patch"], cwd=staged, check=True)
    assert sha256((staged / "crate_puzzle.py").read_bytes()).hexdigest() == pins["trial"]["crate_puzzle.py"]
    shutil.copyfile(HERE / "test_covered_target.py", staged / "tests/test_covered_target.py")
    return pack_staged(staged, sdk, destination, pins["parent"], pins["trial"])


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for name in ("source", "sdk", "destination"):
        p.add_argument(name, type=Path)
    a = p.parse_args()
    print(build(a.source.resolve(), a.sdk.resolve(), a.destination.resolve()))
