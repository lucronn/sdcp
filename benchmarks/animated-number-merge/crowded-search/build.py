"""Rebuild and install the experimental notebook from the selected release."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
SELECTED = BENCH / "four-color-memory/four-sampled-colors/recurring-readings"
sys.path.insert(0, str(BENCH / "racing-health/racing-side-clearance"))
from release_package import pack_staged


def prepare(archive, staged):
    selected = json.loads((SELECTED / "release.json").read_bytes())
    if sha256(archive.read_bytes()).hexdigest() != selected["source"]:
        raise ValueError("Expected the selected public source")
    with tarfile.open(archive) as bundle:
        bundle.extractall(staged, filter="data")
    subprocess.run(["patch", "-p1", "-i", HERE / "search.patch"], cwd=staged, check=True)
    shutil.copyfile(HERE / "test_crowded_search.py", staged / "tests/test_crowded_search.py")
    return selected


def build(archive, kit, output):
    output.mkdir()
    staged = output / "source"
    parent = prepare(archive, staged)
    record = json.loads((HERE / "candidate.json").read_bytes())
    return pack_staged(staged, kit, output, parent, record)


if __name__ == "__main__":
    build(*(Path(arg).resolve() for arg in sys.argv[1:]))
