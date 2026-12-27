"""Rerun the known development board separately from the two fresh courses."""
import json
from pathlib import Path
import sys

from faint_courses import CASES, COLOR, play

ORIGINAL=((990,620),"2033-06-11","shade-circles-v1")


def run(source,kit,selected,revised,root):
    from runpy import run_path
    assert run_path(str(COLOR/"stage.py"))["CASES"]["circles"][1:]==ORIGINAL
    CASES["original"]=ORIGINAL
    play(source,kit,selected,revised,root,["original"])


if __name__=="__main__":
    run(*(Path(a).resolve() for a in sys.argv[1:]))
