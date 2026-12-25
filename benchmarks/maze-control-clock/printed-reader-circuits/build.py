"""Build the post-game report from the exact public practice source and test its installation."""
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

from circuits import BENCH, CANDIDATE, HERE, digest, read

sys.path.insert(0, str(BENCH / "racing-health/racing-side-clearance"))
from release_package import pack_staged


def build(source, kit, output):
    parent = read(CANDIDATE / "package.json")
    if digest(source) != parent["source"]:
        raise ValueError("Expected the printed menu regions practice source")
    output.mkdir()
    staged = output / "source"
    with tarfile.open(source) as bundle:
        bundle.extractall(staged, filter="data")
    subprocess.run(["patch", "-p1", "-i", HERE / "practice-report.patch"], cwd=staged, check=True)
    shutil.copyfile(HERE / "test_gap_budget.py", staged / "tests/test_gap_budget.py")
    return pack_staged(staged, kit, output, parent, parent)


if __name__ == "__main__":
    build(*(Path(v).resolve() for v in sys.argv[1:]))
