"""Compare one-minute games on the two recorded animated scorecard failures."""
import json
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from trials import BENCH, STUDY, load, trials

CASES = (
    ("july2","2031-07-02","painted-title-july2-v1",("revised","parent")),
    ("july14","2031-07-14","painted-title-july14-v1",("parent","revised")),
    ("aug3","2031-08-03","painted-scorecard-aug3-v1",("parent","revised")),
    ("aug15","2031-08-15","painted-scorecard-aug15-v1",("revised","parent")),
)
SIZES = ((896,672),(928,696),(852,640),(976,736))


def native(root):
    previous, candidate = root/"parent",root/"candidate"
    stage = run_path(str(BENCH/"submission-output/public-roster/hosted-linux/prepare.py"))["stage"]
    stage(previous,notebook_release={**load(HERE.parent/"package.json"),"release":"pictured-flight-restart"},
          keep_source_archive=True)
    (previous/"installed").symlink_to(previous/"source",target_is_directory=True)
    kit=previous/"kit"
    built=run_path(str(HERE/"build.py"))["build"](previous/"practice-source.tar.gz",kit,candidate)
    if built!=load(HERE/"package.json"):
        raise ValueError("Linux package differs from the frozen experiment")
    course=run_path(str(STUDY/"stage.py"))["stage"]
    for case,size in zip(CASES,SIZES,strict=True):
        course(kit,root/("kit-"+case[0]),*size)
    trials(root,previous,candidate,CASES[:2],study=HERE,minutes=1)
    trials(root,previous,candidate,CASES[2:],study=HERE,minutes=.75)
    out=root/"reader-evidence"
    out.mkdir()
    folders=[f"{case[0]}-{role}" for case in CASES for role in ("parent","revised")]
    archive=run_path(str(STUDY.parent/"court-and-opening/pack_cameras.py"))["pack"](
        root,out/"moving-scorecard-ubuntu.tar.gz",folders)
    (out/"archive.json").write_text(json.dumps(archive,indent=2)+"\n")
    for name in folders:
        r=load(root/name/"practice.json")
        expected = 224 if name.startswith("aug") else 299
        if r["steps"]!=expected or any(r[k] for k in ("refused","dropped","agent_errors")):
            raise ValueError(f"Incomplete game in {name}")


if __name__ == "__main__":
    native(Path(sys.argv[1]).resolve())
