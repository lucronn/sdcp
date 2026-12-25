"""Install the follow-up over the verified quoted-menu release and rebuild its notebook."""
from hashlib import sha256
from pathlib import Path
import sys
import shutil
import subprocess
import tarfile
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from build import BENCH, read


def build_crop(parent,kit,out):
    sys.path.insert(0,str(BENCH/"racing-health/racing-side-clearance"))
    from release_package import pack_staged
    pin=read(HERE.parent/"package.json")
    if sha256(parent.read_bytes()).hexdigest()!=pin["source"]:
        raise ValueError("Unexpected quoted-menu source")
    out.mkdir()
    src=out/"source"
    with tarfile.open(parent) as t:
        t.extractall(src,filter="data")
    subprocess.run(["patch","-p1","-i",HERE/"crop.patch"],cwd=src,check=True)
    shutil.copyfile(HERE/"test_clipped_print.py",src/"tests/test_clipped_print.py")
    return pack_staged(src,kit,out,pin,read(HERE/"candidate.json"))


if __name__=="__main__":
    build_crop(*(Path(v).resolve() for v in sys.argv[1:]))
