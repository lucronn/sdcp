"""Archive complete organizer evidence, the notebook save and the returned player's replies."""
from argparse import ArgumentParser
from hashlib import sha256
import gzip
import json
from pathlib import Path
from runpy import run_path
import shutil
import tarfile
from tempfile import TemporaryDirectory

from match import HERE, PADDLE


def courts(root, roles, output):
    archive=run_path(str(PADDLE.parent/"mixed-practice-roster/evidence.py"))["archive"]
    with TemporaryDirectory(dir=output.parent) as tmp:
        area=Path(tmp)
        shutil.copyfile(root/"fixtures.json",area/"fixtures.json")
        for case in roles:
            for role in ("selected","trial"):
                name=case+"-"+role
                assert (root/name/"pictures.json").is_file() and (root/name/"practice.json").is_file()
                shutil.copytree(root/name,area/name,ignore=shutil.ignore_patterns("opening","notebook","__pycache__"))
        return archive(area,output)


def kaggle(root, output):
    with TemporaryDirectory() as tmp:
        folder=Path(tmp)
        for name in ("hosted.json","submission.parquet"):
            shutil.copyfile(root/"verified"/name,folder/name)
        for case in ("exchanged","handoff","late"):
            dest=folder/case
            dest.mkdir()
            shutil.copyfile(root/case/"comparison.json",dest/"comparison.json")
            raw=(root/case/"comparisons.jsonl").read_bytes()
            (dest/"comparisons.jsonl.gz").write_bytes(gzip.compress(raw,mtime=0))
        with tarfile.open(output,"w:gz") as f:
            for path in sorted(folder.rglob("*")):
                if path.is_file():
                    f.add(path,arcname=path.relative_to(folder),recursive=False)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("kind",choices=("courts","kaggle"))
    cli.add_argument("source",type=Path)
    cli.add_argument("output",type=Path)
    cli.add_argument("--cases",nargs="+",default=["correct","exchanged","handoff"])
    a=cli.parse_args()
    if a.kind=="courts":
        print(json.dumps(courts(a.source,a.cases,a.output)))
    else:
        kaggle(a.source,a.output)
