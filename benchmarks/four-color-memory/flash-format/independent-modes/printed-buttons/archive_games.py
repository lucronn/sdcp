"""Package each registered game's original JPEGs, organizer scorecard and control receipts."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import tarfile

HERE=Path(__file__).resolve().parent
archive=run_path(str(HERE.parents[2]/"one-new-light/archive.py"))["archive_group"]


def bundle(root,output):
    cases=json.loads((HERE/"cases.json").read_bytes())
    output.mkdir(parents=True,exist_ok=True)
    for case,settings in cases.items():
        archive(root,output/("mac-"+case+".tar.xz"),[case+"-"+role for role in settings[4]])


def bundle_files(source,target,name):
    with tarfile.open(target,"w:xz",preset=3) as tar:
        for file in sorted(source.rglob("*")):
            if file.is_file():
                entry=tarfile.TarInfo((Path(name)/file.relative_to(source)).as_posix())
                entry.size=file.stat().st_size
                with file.open("rb") as stream:
                    tar.addfile(entry,stream)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("records",type=Path)
    cli.add_argument("output",type=Path)
    cli.add_argument("--inventory",action="store_true")
    a=cli.parse_args()
    if a.inventory:
        print(json.dumps({f.name:{"bytes":f.stat().st_size,"sha256":sha256(f.read_bytes()).hexdigest()}
                          for f in sorted(a.output.glob("*.tar.xz"))},indent=2))
    else:
        bundle(a.records,a.output)
