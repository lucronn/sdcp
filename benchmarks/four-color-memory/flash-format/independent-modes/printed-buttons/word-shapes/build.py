"""Rebuild the frozen practice notebook and run its installed tests."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
BENCH = next(p for p in HERE.parents if p.name == "benchmarks")
sys.path.insert(0, str(BENCH / "racing-health/racing-side-clearance"))
from release_package import pack_staged


def build(archive, kit, output):
    parent = json.loads((BENCH / "four-color-memory/four-sampled-colors/recurring-readings/release.json").read_bytes())
    trial = json.loads((HERE / "candidate.json").read_bytes())
    if sha256(archive.read_bytes()).hexdigest() != parent["source"]:
        raise ValueError("Unexpected starting notebook source")
    output.mkdir()
    staged = output / "source"
    with tarfile.open(archive) as packed:
        packed.extractall(staged, filter="data")
    subprocess.run(["patch", "-p1", "-i", HERE / "reader.patch"], cwd=staged, check=True)
    if sha256((staged / "button_print.py").read_bytes()).hexdigest() != trial["reader"]:
        raise ValueError("Reader differs from the frozen source")
    test = HERE / "test_word_shapes.py"
    shutil.copyfile(test, staged / "tests" / test.name)
    return pack_staged(staged, kit, output, parent, trial)


if __name__ == "__main__":
    print(build(*(Path(arg).resolve() for arg in sys.argv[1:])))
