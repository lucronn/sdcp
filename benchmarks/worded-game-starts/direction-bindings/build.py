"""Rebuild the movement-legend candidate from the selected public archive."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
PARENT = BENCH / "four-color-memory/four-sampled-colors/recurring-readings"
sys.path.insert(0, str(BENCH / "racing-health/racing-side-clearance"))
from release_package import pack_staged


def build(archive, kit, output):
    pin = json.loads((PARENT / "release.json").read_bytes())
    assert sha256(archive.read_bytes()).hexdigest() == pin["source"]
    output.mkdir()
    source = output / "source"
    with tarfile.open(archive) as inputs:
        inputs.extractall(source, filter="data")
    subprocess.run(["patch", "-p1", "-i", HERE / "bindings.patch"], cwd=source, check=True)
    shutil.copyfile(HERE / "test_direction_bindings.py", source / "tests/test_direction_bindings.py")
    candidate = json.loads((HERE / "candidate.json").read_bytes())
    assert sha256((source / "agent.py").read_bytes()).hexdigest() == candidate["agent"]
    return pack_staged(source, kit, output, pin, candidate)


if __name__ == "__main__":
    print(build(*(Path(p).resolve() for p in sys.argv[1:])))
