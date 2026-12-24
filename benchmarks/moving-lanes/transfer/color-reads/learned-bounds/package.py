"""Rebuild either candidate from the original public practice download."""
import argparse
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

PARENT = "5307b5782b000c4ff290fc6649d007c77cade7af82dc7e78306ba2c65adaa8ae"


def package(base, kit, output, *, road=False):
    if sha256(base.read_bytes()).hexdigest() != PARENT:
        raise ValueError("The source archive differs from the original selected release")
    manifest=json.loads((BENCH/"submission-output/public-roster/hosted-linux/inputs.json").read_bytes())
    for name, expected in manifest["files"].items():
        if sha256((kit/name).read_bytes()).hexdigest()!=expected:
            raise ValueError("Organizer kit differs at " + name)
    output.mkdir(parents=True,exist_ok=False)
    staged=output/"staged"
    with tarfile.open(base) as archive:
        archive.extractall(staged,filter="data")
    patches=[HERE/"reader.patch", HERE/"columns.patch"]
    tests=[HERE/"test_learned_color.py"]
    book=json.loads((HERE/"notebooks.json").read_bytes())["candidate"]
    if road:
        patches.append(HERE/"road-margins/road.patch")
        tests.append(HERE/"road-margins/test_road_margins.py")
        book=json.loads((HERE/"road-margins/notebook.json").read_bytes())["candidate"]
    for change in patches:
        subprocess.run(["patch","-p1","-i",change],cwd=staged,check=True)
    for test in tests:
        shutil.copyfile(test,staged/"tests"/test.name)
    return pack_staged(staged,kit,output,{"source":PARENT},{"notebook":book})


if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("base","kit","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("--road",action="store_true")
    args=cli.parse_args()
    print(json.dumps(package(args.base.resolve(),args.kit.resolve(),args.output.resolve(),road=args.road),indent=2))
