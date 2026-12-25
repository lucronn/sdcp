"""Build the recurring-color notebook from the selected release and its source patch."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[2]
PARENT = HERE.parents[1] / "visible-click-response/contest-selection/first-fade"
sys.path.insert(0, str(BENCH / "racing-health/racing-side-clearance"))
from release_package import pack_staged


def build(archive, kit, output):
    source_pin = json.loads((PARENT / "release.json").read_bytes())
    candidate = json.loads((HERE / "candidate.json").read_bytes())
    if sha256(archive.read_bytes()).hexdigest() != source_pin["source"]:
        raise ValueError("Wrong starting notebook source")
    output.mkdir()
    staged = output / "source"
    with tarfile.open(archive) as packed:
        packed.extractall(staged, filter="data")
    subprocess.run(["patch", "-p1", "-i", HERE / "recurring.patch"], cwd=staged, check=True)
    test = HERE / "test_recurring_readings.py"
    shutil.copyfile(test, staged / "tests" / test.name)
    assert sha256((staged / "flash_sequence.py").read_bytes()).hexdigest() == candidate["reader"]
    return pack_staged(staged, kit, output, source_pin, candidate)


if __name__ == "__main__":
    print(build(*(Path(s).resolve() for s in sys.argv[1:])))
