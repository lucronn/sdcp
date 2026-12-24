"""Build a clean follow-up from the frozen printed-button source archive."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
import tarfile

from update_source import update

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[4]/"racing-health/racing-side-clearance"))
from release_package import pack_staged


def package(parent,kit,root):
    pins=json.loads((HERE.parent/"candidate.json").read_bytes())
    trial=json.loads((HERE/"builds.json").read_bytes())["trial"]
    assert sha256(parent.read_bytes()).hexdigest()==pins["source"]
    root.mkdir(parents=True)
    staged=root/"staged"
    with tarfile.open(parent) as tar:
        tar.extractall(staged,filter="data")
    update(staged)
    shutil.copyfile(HERE/"test_memory_configuration.py",staged/"tests/test_memory_configuration.py")
    for field,name in (("agent","agent.py"),("button_print","button_print.py")):
        assert sha256((staged/name).read_bytes()).hexdigest()==trial[field]
    return pack_staged(staged,kit,root,pins,trial)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for field in ("parent","kit","root"):
        cli.add_argument(field,type=Path)
    a=cli.parse_args()
    print(json.dumps(package(a.parent,a.kit,a.root),indent=2))
