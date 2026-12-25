"""Rebuild the same optical notebook with its English reader prepared before listening."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
BENCH = next(p for p in HERE.parents if p.name == "benchmarks")
sys.path.insert(0, str(BENCH / "racing-health/racing-side-clearance"))
from release_package import pack_staged


def build(source, kit, output):
    parent = json.loads((HERE.parent / "package.json").read_bytes())
    candidate = json.loads((HERE / "candidate.json").read_bytes())
    assert sha256(source.read_bytes()).hexdigest() == parent["source"]
    output.mkdir()
    stage = output / "source"
    with tarfile.open(source) as packed:
        packed.extractall(stage, filter="data")
    subprocess.run(["patch", "-p1", "-i", HERE / "notebook-entry.patch"], cwd=stage, check=True)
    return pack_staged(stage, kit, output, parent, candidate)


if __name__ == "__main__":
    print(build(*(Path(arg).resolve() for arg in sys.argv[1:])))
