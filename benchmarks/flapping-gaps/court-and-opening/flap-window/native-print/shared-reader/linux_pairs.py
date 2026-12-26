"""Read the pictures from both Ubuntu course pairs and preserve any missing decision."""
from pathlib import Path
from runpy import run_path
import json
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent

if __name__=="__main__":
    archive,kit,parent_cameras=map(Path,sys.argv[1:])
    check=run_path(str(HERE.parents[1]/"ubuntu_scores.py"))["check"]
    with TemporaryDirectory() as tmp,tarfile.open(archive) as data:
        dest=Path(tmp)
        data.extractall(dest,filter="data")
        rows=check(dest,kit,parent_cameras/"last-author-before",studies=(HERE.parent,HERE),report_schedule=True,
                   extra_calibration={"third-author":(parent_cameras/"third-author-after",HERE.parent/"ubuntu-840-anchors.json")})
    print(json.dumps(rows,indent=2))
