"""Rebuild the frozen printed-button participant from its public parent."""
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
sys.path.insert(0,str(BENCH/"racing-health/racing-side-clearance"))
from release_package import pack_staged


def package(parent, kit, output):
    original = json.loads((HERE.parent/"candidate.json").read_bytes())
    trial = json.loads((HERE/"builds.json").read_bytes())["trial"]
    assert sha256(parent.read_bytes()).hexdigest() == original["source"]
    output.mkdir(parents=True)
    staged = output/"staged"
    with tarfile.open(parent) as archive:
        archive.extractall(staged,filter="data")
    subprocess.run(["patch","-p1","-i",HERE/"reader.patch"],cwd=staged,check=True)
    shutil.copyfile(HERE/"button_print.py",staged/"button_print.py")
    shutil.copyfile(HERE/"test_printed_button.py",staged/"tests/test_printed_button.py")
    for field,name in (("agent","agent.py"),("button_print","button_print.py"),("builder","build_submission.py")):
        assert sha256((staged/name).read_bytes()).hexdigest()==trial[field]
    return pack_staged(staged,kit,output,original,trial)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for arg in ("parent","kit","output"):
        cli.add_argument(arg,type=Path)
    a=cli.parse_args()
    print(json.dumps(package(a.parent.resolve(),a.kit.resolve(),a.output.resolve()),indent=2))
