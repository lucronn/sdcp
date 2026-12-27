"""Rebuild the frozen package on Ubuntu and retain each original game camera."""
import json
from pathlib import Path
from runpy import run_path
import sys
import tarfile

from build import build
from faint_courses import BASE, CASES, COLOR, HERE, play


def run(root, original=False):
    prepare=run_path(str(COLOR.parent/"submission-output/public-roster/hosted-linux/prepare.py"))["stage"]
    source=root/"input"
    pins=json.loads((BASE/"package.json").read_bytes())
    prepare(source,notebook_release={**pins,"release":"pictured-start-label"},keep_source_archive=True)
    receipt=build(source/"practice-source.tar.gz",source/"kit",root/"build")
    assert receipt==json.loads((HERE/"package.json").read_bytes())
    output=root/"evidence"
    output.mkdir()
    (output/"package.json").write_text(json.dumps(receipt,indent=2)+"\n")
    ring=COLOR.parent/"ring-stacking"
    sys.path.insert(0,str(ring))
    add=run_path(str(ring/"archives.py"))["add_game"]
    cases=tuple(CASES)
    if original:
        from original_course import ORIGINAL
        CASES["original"]=ORIGINAL
        cases=("original",)
    for case in cases:
        games=root/"games"
        play(source/"source",source/"kit",source/"sdcp-contest.ipynb",root/"build/sdcp-contest.ipynb",games,[case])
        with tarfile.open(output/(case+".tar.gz"),"x:gz",compresslevel=3) as out:
            for role in ("selected","revised"):
                name=role+"-"+case
                add(out,name,games/name)


if __name__=="__main__":
    run(Path(sys.argv[1]).resolve(),sys.argv[2:]==["--original"])
