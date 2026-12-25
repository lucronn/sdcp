"""Rebuild the frozen deadline experiment using the serial single-thread reader as its source."""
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
    previous = json.loads((HERE.parent / "package.json").read_bytes())
    if sha256(source.read_bytes()).hexdigest() != previous["source"]:
        raise ValueError("Expected the released single-thread reader source")
    candidate = json.loads((HERE / "candidate.json").read_bytes())
    output.mkdir()
    staged = output / "source"
    with tarfile.open(source) as archive:
        archive.extractall(staged, filter="data")
    subprocess.run(["patch", "-p1", "-i", HERE / "worker.patch"], cwd=staged, check=True)
    shutil.copyfile(HERE / "test_paired_menu.py", staged / "tests/test_paired_menu.py")
    return pack_staged(staged, kit, output, previous, candidate)


if __name__ == "__main__":
    print(build(*(Path(p).resolve() for p in sys.argv[1:])))
