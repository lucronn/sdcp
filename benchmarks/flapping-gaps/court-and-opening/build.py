"""Rebuild the court-boundary and opening revision from the first flight trial."""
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

def build(parent,kit,root):
    pins=json.loads((HERE.parent/"package.json").read_bytes())
    if sha256(parent.read_bytes()).hexdigest()!=pins["source"]:
        raise ValueError("Unexpected parent flight archive")
    staged=root/"staged"
    staged.mkdir(parents=True)
    with tarfile.open(parent) as source:
        source.extractall(staged,filter="data")
    shutil.copyfile(HERE/"flap_flight.py",staged/"flap_flight.py")
    test=HERE/"test_flight_board_edges.py"
    shutil.copyfile(test,staged/"tests"/test.name)
    book=root/"from-source.ipynb"
    subprocess.run([sys.executable,"build_submission.py",book],cwd=staged,check=True,
                   env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"})
    target={"agent":sha256((staged/"agent.py").read_bytes()).hexdigest(),
            "notebook":sha256(book.read_bytes()).hexdigest(),
            "additional_native_helpers":["fifteen_walk_v1.so"]}
    sys.path.insert(0,str(BENCH/"racing-health/racing-side-clearance"))
    from release_package import pack_staged
    return pack_staged(staged,kit,root,pins,target)

if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("parent","kit","root"):
        cli.add_argument(name,type=lambda s:Path(s).resolve())
    print(json.dumps(build(**vars(cli.parse_args())),indent=2))
