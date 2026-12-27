"""Rebuild the split-word parent and the measured retry candidate, then run the organizer pairs."""
import json
from pathlib import Path
from runpy import run_path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[3]))
from trials import BENCH, STUDY, load, trials

CASES=(
    ("july2","2031-07-02","painted-title-july2-v1",("revised","parent")),
    ("july14","2031-07-14","painted-title-july14-v1",("parent","revised")),
    ("sept4","2031-09-04","painted-retry-sept4-v1",("revised","parent")),
    ("sept17","2031-09-17","painted-retry-sept17-v1",("parent","revised")),
)
SIZES=((896,672),(928,696),(884,664),(956,716))


def native(root):
    base,previous,candidate=root/"base",root/"parent",root/"candidate"
    stage=run_path(str(BENCH/"submission-output/public-roster/hosted-linux/prepare.py"))["stage"]
    stage(base,notebook_release={**load(HERE.parents[1]/"package.json"),"release":"pictured-flight-restart"},
          keep_source_archive=True)
    kit=base/"kit"
    for folder,src,study in ((previous,base,HERE.parent),(candidate,previous,HERE)):
        built=run_path(str(study/"build.py"))["build"](src/"practice-source.tar.gz",kit,folder)
        if built!=load(study/"package.json"):
            raise ValueError(f"Linux package differs in {study.name}")
    course=run_path(str(STUDY/"stage.py"))["stage"]
    for case,size in zip(CASES,SIZES,strict=True):
        course(kit,root/("kit-"+case[0]),*size)
    trials(root,previous,candidate,CASES[:2],study=HERE,minutes=1)
    trials(root,previous,candidate,CASES[2:],study=HERE,minutes=.75)
    out=root/"reader-evidence"
    out.mkdir()
    folders=[f"{case[0]}-{role}" for case in CASES for role in ("parent","revised")]
    archive=run_path(str(STUDY.parent/"court-and-opening/pack_cameras.py"))["pack"](
        root,out/"confirmed-scorecard-ubuntu.tar.gz",folders)
    (out/"archive.json").write_text(json.dumps(archive,indent=2)+"\n")
    for name in folders:
        rec=load(root/name/"practice.json")
        expected=299 if name.startswith("july") else 224
        if rec["steps"]!=expected or any(rec[k] for k in ("refused","dropped","agent_errors")):
            raise ValueError(f"Incomplete game in {name}")


if __name__=="__main__":
    native(Path(sys.argv[1]).resolve())
