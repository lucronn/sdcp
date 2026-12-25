"""Rebuild the spelling comparison from the published per-word source archive."""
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


def build(source, kit, output):
    previous = HERE.parent / "word-shapes/other-button/per-word/release.json"
    parent = json.loads(previous.read_bytes())
    trial = json.loads((HERE / "candidate.json").read_bytes())
    if sha256(source.read_bytes()).hexdigest() != parent["source"]:
        raise ValueError("Wrong source archive for the per-word reader")
    output.mkdir()
    staged = output / "source"
    with tarfile.open(source) as archive:
        archive.extractall(staged, filter="data")
    subprocess.run(["patch", "-p1", "-i", HERE / "reader.patch"], cwd=staged, check=True)
    if sha256((staged / "button_print.py").read_bytes()).hexdigest() != trial["reader"]:
        raise ValueError("Optical reader differs from the frozen version")
    shutil.copyfile(HERE / "test_stable_spelling.py", staged / "tests/test_stable_spelling.py")
    return pack_staged(staged, kit, output, parent, trial)


if __name__ == "__main__":
    print(build(*(Path(arg).resolve() for arg in sys.argv[1:])))
