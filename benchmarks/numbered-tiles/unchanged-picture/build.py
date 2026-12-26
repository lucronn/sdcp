"""Rebuild the image-reuse trial from the published participant sources."""
from argparse import ArgumentParser
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

HERE=Path(__file__).resolve().parent
BENCH=HERE.parents[1]
BASE=BENCH/"submission-output/runner-and-fifteen"

def build(parent,kit,root):
    pins=json.loads((BASE/"package.json").read_bytes())
    if sha256(parent.read_bytes()).hexdigest()!=pins["source"]:
        raise ValueError("The source is not the selected combined notebook")
    staged=root/"staged"
    staged.mkdir(parents=True)
    with tarfile.open(parent) as source:
        source.extractall(staged,filter="data")
    subprocess.run(["patch","-p1","-i",HERE/"reader.patch"],cwd=staged,check=True)
    test=HERE/"test_repeated_puzzle_picture.py"
    shutil.copyfile(test,staged/"tests"/test.name)
    scratch=root/"from-source.ipynb"
    subprocess.run([sys.executable,"build_submission.py",scratch],cwd=staged,check=True,
                   env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"})
    target={"agent":sha256((staged/"agent.py").read_bytes()).hexdigest(),
            "notebook":sha256(scratch.read_bytes()).hexdigest(),
            "additional_native_helpers":["fifteen_walk_v1.so"]}
    sys.path.insert(0,str(BENCH/"racing-health/racing-side-clearance"))
    from release_package import pack_staged
    receipt=pack_staged(staged,kit,root,pins,target)
    assert receipt["installed_tests"]==pins["installed_tests"]+3
    return receipt

if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("parent","kit","root"):
        cli.add_argument(name,type=lambda s:Path(s).resolve())
    print(json.dumps(build(**vars(cli.parse_args())),indent=2))
