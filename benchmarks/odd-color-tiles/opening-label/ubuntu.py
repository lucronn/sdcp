"""Build the frozen menu reader and archive the two new course pairs on Ubuntu."""
import json
from pathlib import Path
from runpy import run_path
import sys
import tarfile

from build import build
from opening_courses import HERE,PARENT,CASES,play


def main(root):
    prep=run_path(str(PARENT.parent/"submission-output/public-roster/hosted-linux/prepare.py"))["stage"]
    base=root/"input"
    pins=json.loads((PARENT/"package.json").read_bytes())
    prep(base,notebook_release={**pins,"release":"different-colored-piece"},keep_source_archive=True)
    receipt=build(base/"practice-source.tar.gz",base/"kit",root/"build")
    assert receipt==json.loads((HERE/"package.json").read_bytes())
    target=root/"evidence"
    target.mkdir()
    (target/"package.json").write_text(json.dumps(receipt,indent=2)+"\n")
    ring=PARENT.parent/"ring-stacking"
    sys.path.insert(0,str(ring))
    add=run_path(str(ring/"archives.py"))["add_game"]
    for case in CASES:
        games=root/"games"
        play(base/"source",base/"kit",base/"sdcp-contest.ipynb",root/"build/sdcp-contest.ipynb",games,[case])
        with tarfile.open(target/(case+".tar.gz"),"x:gz",compresslevel=3) as archive:
            for role in ("first","revised"):
                name=role+"-"+case
                add(archive,name,games/name)


if __name__=="__main__":
    main(Path(sys.argv[1]).resolve())
