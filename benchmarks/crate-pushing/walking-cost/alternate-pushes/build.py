"""Build the experimental notebook from the selected release and run its installed tests."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
CRATES = HERE.parents[1]
BENCH = CRATES.parent
sys.path.insert(0, str(BENCH / "racing-health/racing-side-clearance"))
from release_package import pack_staged


def build(source, sdk, out):
    parent = json.loads((CRATES / "pictured-movement/release.json").read_bytes())
    assert sha256(source.read_bytes()).hexdigest() == parent["source"]
    out.mkdir(parents=True)
    stage = out / "staged"
    with tarfile.open(source) as files:
        files.extractall(stage, filter="data")
    subprocess.run(["patch", "-p1", "-i", HERE/"planner.patch"], cwd=stage, check=True)
    shutil.copyfile(HERE/"test_warehouse_footsteps.py", stage/"tests/test_warehouse_footsteps.py")
    first = out/"first.ipynb"
    subprocess.run([sys.executable, "build_submission.py", first], cwd=stage, check=True)
    digest = sha256(first.read_bytes()).hexdigest()
    result = pack_staged(stage, sdk, out, parent, {"notebook":digest})
    first.unlink()
    if (HERE/"builds.json").is_file():
        pinned = json.loads((HERE/"builds.json").read_bytes())
        assert all(result[k] == pinned[k] for k in ("notebook","source","parent"))
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("source","sdk","out"):
        p.add_argument(name,type=Path)
    a = p.parse_args()
    print(build(a.source.resolve(),a.sdk.resolve(),a.out.resolve()))
