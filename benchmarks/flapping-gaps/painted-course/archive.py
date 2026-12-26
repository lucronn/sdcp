"""Archive every study camera and recount both registered comparisons after extraction."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
import tarfile
from tempfile import TemporaryDirectory

from audit import audit

HERE=Path(__file__).resolve().parent
FOLDERS={"baseline","start-baseline","gravity-pilot","mark-pilot","april1-candidate",
         *(f"{case}-{role}" for case in ("april8","april19") for role in ("selected","candidate","shared-start")),
         "april30-selected","april30-shared-start"}


def restore(archive,kit):
    with TemporaryDirectory() as scratch,tarfile.open(archive) as tar:
        root=Path(scratch)
        tar.extractall(root,filter="data")
        second=run_path(str(HERE/"documented-start/audit_start.py"))["audit_start"]
        for path,actual in ((HERE/"results.json",audit(root,kit)),(HERE/"documented-start/results.json",second(root,kit))):
            if json.loads(path.read_bytes())!=actual:
                raise ValueError(f"Restored results differ from {path}")
    return {"bytes":archive.stat().st_size,"sha256":sha256(archive.read_bytes()).hexdigest(),"restored":True}


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("path",type=Path)
    cli.add_argument("kit",type=Path)
    cli.add_argument("--pack",type=Path,help="Build a new archive from this recordings directory")
    args=cli.parse_args()
    if args.pack:
        pack=run_path(str(HERE.parent/"court-and-opening/pack_cameras.py"))["pack"]
        print(json.dumps(pack(args.pack,args.path,FOLDERS)),file=sys.stderr)
    print(json.dumps(restore(args.path,args.kit),indent=2))
