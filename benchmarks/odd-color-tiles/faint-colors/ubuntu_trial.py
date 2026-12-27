"""Rebuild the frozen package on Ubuntu and retain each original game camera."""
import json
from pathlib import Path
from runpy import run_path
import sys
import tarfile

from build import build
from faint_courses import BASE, CASES, COLOR, HERE, WIN_COURSES, play


def run(root, course_set):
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
    cases=CASES
    if course_set=="original":
        from original_course import ORIGINAL
        cases={"original":ORIGINAL}
    elif course_set=="win":
        cases=WIN_COURSES
    for case in cases:
        games=root/"games"
        play(source/"source",source/"kit",source/"sdcp-contest.ipynb",root/"build/sdcp-contest.ipynb",games,[case],cases)
        with tarfile.open(output/(case+".tar.gz"),"x:gz",compresslevel=3) as out:
            for role in ("selected","revised"):
                name=role+"-"+case
                add(out,name,games/name)


if __name__=="__main__":
    from argparse import ArgumentParser
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("root",type=Path)
    modes=cli.add_mutually_exclusive_group()
    modes.add_argument("--original",dest="course_set",action="store_const",const="original")
    modes.add_argument("--win-courses",dest="course_set",action="store_const",const="win")
    args=cli.parse_args()
    run(args.root.resolve(),args.course_set)
