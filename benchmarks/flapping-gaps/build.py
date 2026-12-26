"""Rebuild the flap trial from the selected numbered-picture-reuse participant."""
from argparse import ArgumentParser
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

from integrate import integrate

HERE=Path(__file__).resolve().parent
BENCH=HERE.parent

def build(parent,kit,root):
    pins=json.loads((BENCH/"numbered-tiles/unchanged-picture/package.json").read_bytes())
    if sha256(parent.read_bytes()).hexdigest()!=pins["source"]:
        raise ValueError("Unexpected parent archive")
    staged=root/"staged"
    staged.mkdir(parents=True)
    with tarfile.open(parent) as source:
        source.extractall(staged,filter="data")
    integrate(staged)
    test=HERE/"test_flap_flight.py"
    shutil.copyfile(test,staged/"tests"/test.name)
    book=root/"from-source.ipynb"
    subprocess.run([sys.executable,"build_submission.py",book],cwd=staged,check=True,
                   env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"})
    trial={"agent":sha256((staged/"agent.py").read_bytes()).hexdigest(),
           "notebook":sha256(book.read_bytes()).hexdigest(),
           "additional_native_helpers":["fifteen_walk_v1.so"]}
    sys.path.insert(0,str(BENCH/"racing-health/racing-side-clearance"))
    from release_package import pack_staged
    return pack_staged(staged,kit,root,pins,trial)

if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("parent","kit","root"):
        cli.add_argument(name,type=lambda s:Path(s).resolve())
    print(json.dumps(build(**vars(cli.parse_args())),indent=2))
