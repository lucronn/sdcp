"""Apply the movement change to the released source, rebuild and run the installed suite."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]


def build(source, kit, out):
    sys.path.insert(0, str(BENCH/"racing-health/racing-side-clearance"))
    from release_package import pack_staged
    parent = json.loads((BENCH/"worded-game-starts/direction-bindings/sentences/release.json").read_bytes())
    trial = json.loads((HERE/"candidate.json").read_bytes())
    assert sha256(source.read_bytes()).hexdigest() == parent["source"]
    stage = out/"staged"
    stage.mkdir(parents=True)
    with tarfile.open(source) as archive:
        archive.extractall(stage,filter="data")
    subprocess.run(["patch","-p1","-i",str(HERE/"movement.patch")],cwd=stage,check=True)
    assert sha256((stage/"crate_puzzle.py").read_bytes()).hexdigest() == trial["crate_module"]
    shutil.copyfile(HERE/"test_pictured_directions.py", stage/"tests/test_pictured_directions.py")
    return pack_staged(stage, kit, out, parent, trial)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("selected_source","kit","output"):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    print(build(a.selected_source.resolve(),a.kit.resolve(),a.output.resolve()))
