"""Run one preregistered course with two frozen notebooks on the native Linux runner."""
from pathlib import Path
from runpy import run_path
import json
import shutil
import sys

from build import BASE,BENCH,HERE,build
from race import pair
from score import pack,result


def run(root,case):
    selected=root/"input"
    prepare=run_path(str(BENCH/"submission-output/public-roster/hosted-linux/prepare.py"))["stage"]
    pins=json.loads((BASE/"package.json").read_bytes())
    prepare(selected,notebook_release={**pins,"release":"faint-piece-colors"},keep_source_archive=True)
    trial=root/"trial"
    kit=selected/"kit"
    package=build(selected/"practice-source.tar.gz",kit,trial)
    assert package==json.loads((HERE/"package.json").read_bytes())
    games=root/"games"
    previous=selected/"sdcp-contest.ipynb"
    revised=trial/"sdcp-contest.ipynb"
    pair(games,case,selected/"source",kit,previous,revised)
    evidence=root/"evidence"
    evidence.mkdir()
    shutil.copyfile(trial/"package.json",evidence/"package.json")
    report=result(games,case,kit,selected/"source",previous,revised)
    (evidence/("ubuntu-"+case+".json")).write_text(json.dumps(report,indent=2)+"\n")
    pack(games,case,evidence/("ubuntu-"+case+"-games.tar.gz"))


if __name__=="__main__":
    run(Path(sys.argv[1]).resolve(),sys.argv[2])
