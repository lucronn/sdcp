"""Apply the fallback correction to the first frozen trail candidate and rebuild the tested notebook."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import tarfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from play import BENCH,read

sys.path.insert(0,str(BENCH/"racing-health/racing-side-clearance"))
from release_package import pack_staged

def build(source,kit,out):
    prior=read(HERE.parent/"release.json")
    assert sha256(source.read_bytes()).hexdigest()==prior["source"]
    out.mkdir(parents=True)
    staged=out/"staged"
    with tarfile.open(source) as t:
        t.extractall(staged,filter="data")
    subprocess.run(["patch","-p1","-i",HERE/"scope.patch"],cwd=staged,check=True)
    return pack_staged(staged,kit,out,prior,read(HERE/"candidate.json"))

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("source","kit","output"):
        p.add_argument(n,type=lambda s:Path(s).resolve())
    a=p.parse_args()
    print(build(a.source,a.kit,a.output))
