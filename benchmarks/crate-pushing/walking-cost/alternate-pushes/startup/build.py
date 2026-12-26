"""Rebuild the exact startup candidate from the frozen warehouse notebook source."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[3]
sys.path.insert(0, str(BENCH / "racing-health/racing-side-clearance"))
from release_package import pack_staged


def build(source, sdk, out):
    parent = json.loads((HERE.parent/"builds.json").read_bytes())
    assert sha256(source.read_bytes()).hexdigest() == parent["source"]
    out.mkdir(parents=True)
    stage = out/"staged"
    with tarfile.open(source) as archive:
        archive.extractall(stage, filter="data")
    subprocess.run(["patch","-p1","-i",HERE/"startup.patch"],cwd=stage,check=True)
    shutil.copyfile(HERE/"test_startup_rules.py",stage/"tests/test_startup_rules.py")
    initial = out/"first.ipynb"
    subprocess.run([sys.executable,"build_submission.py",initial],cwd=stage,check=True)
    digest = sha256(initial.read_bytes()).hexdigest()
    result = pack_staged(stage,sdk,out,parent,{"notebook":digest})
    initial.unlink()
    if (HERE/"package.json").is_file():
        assert result == json.loads((HERE/"package.json").read_bytes())
    return result


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for key in ("source","kit","out"):
        p.add_argument(key,type=Path)
    a=p.parse_args()
    print(build(a.source.resolve(),a.kit.resolve(),a.out.resolve()))
