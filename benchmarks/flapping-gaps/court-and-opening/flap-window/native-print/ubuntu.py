"""Read the Ubuntu before/after cameras against the labelled previous notebook's scoreboard."""
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory
import tarfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))

def result(bundle,kit):
    check=run_path(str(HERE.parent/"ubuntu_scores.py"))["check"]
    with TemporaryDirectory() as dest,tarfile.open(bundle) as tar:
        root=Path(dest)
        tar.extractall(root,filter="data")
        return check(root,kit,root/"last-author-before",studies=(HERE.parent,HERE),report_schedule=True,
                     extra_calibration={"third-author":(root/"third-author-after",HERE/"ubuntu-840-anchors.json")})

if __name__=="__main__":
    print(json.dumps(result(*map(Path,sys.argv[1:])),indent=2))
