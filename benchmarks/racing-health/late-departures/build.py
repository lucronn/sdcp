"""Build the fast-stripe policy from the pinned selected practice source."""
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
BENCH=HERE.parents[1]
BASE=BENCH/"odd-color-tiles/faint-colors"


def build(parent,kit,dest,*,study=HERE,test='test_fast_stripe.py'):
    pins=json.loads((BASE/"package.json").read_bytes())
    if sha256(parent.read_bytes()).hexdigest()!=pins["source"]:
        raise ValueError("Unexpected selected source archive")
    with TemporaryDirectory() as directory:
        source=Path(directory)/"agent.py"
        with tarfile.open(parent) as archive:
            source.write_bytes(archive.extractfile("agent.py").read())
        subprocess.run(["patch","-p1","-i",str(study/"planner.patch")],cwd=directory,check=True)
        package=run_path(str(BENCH/"flapping-gaps/court-and-opening/flap-window/build.py"))
        return package["build"](parent,kit,dest,base=BASE,updates={
            source:"agent.py",study/test:"tests/"+test})


if __name__=="__main__":
    print(json.dumps(build(*(Path(p).resolve() for p in sys.argv[1:])),indent=2))
