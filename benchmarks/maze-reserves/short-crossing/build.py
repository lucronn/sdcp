"""Build and exercise the trial from the immutable one-square maze release."""
import argparse
from hashlib import file_digest
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
PARENT = HERE.parent / "visible-charge/last-point/reduced-camera/candidate.json"


def digest(file):
    with file.open("rb") as data:
        return file_digest(data,"sha256").hexdigest()


def build(archive, kit, root, *, study=HERE, patch_name="approach.patch", test_name="test_short_crossing.py"):
    parent = json.loads(PARENT.read_bytes())
    if digest(archive) != parent["source"]:
        raise ValueError("Wrong parent source")
    root.mkdir(parents=True)
    stage = root/"staged"
    with tarfile.open(archive) as tar:
        tar.extractall(stage,filter="data")
    subprocess.run([sys.executable,"build_submission.py",root/"parent.ipynb"],cwd=stage,check=True)
    if digest(root/"parent.ipynb") != parent["notebook"]:
        raise ValueError("Parent notebook did not reproduce")
    subprocess.run(["patch","-s","-p1","-i",study/patch_name],cwd=stage,check=True)
    shutil.copyfile(study/test_name,stage/"tests"/test_name)
    trial = root/"candidate.ipynb"
    subprocess.run([sys.executable,"build_submission.py",trial],cwd=stage,check=True)
    expected = dict(notebook=digest(trial),agent=digest(stage/"agent.py"))
    pin = study/"candidate.json"
    if pin.exists() and json.loads(pin.read_bytes())["notebook"] != expected["notebook"]:
        raise ValueError("Different candidate than the frozen notebook")
    sys.path.insert(0,str(BENCH/"racing-health/racing-side-clearance"))
    from release_package import pack_staged
    return pack_staged(stage,kit,root,parent,expected)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("archive","kit","root"):
        cli.add_argument(name,type=Path)
    args=cli.parse_args()
    print(build(args.archive.resolve(),args.kit.resolve(),args.root.resolve()))
