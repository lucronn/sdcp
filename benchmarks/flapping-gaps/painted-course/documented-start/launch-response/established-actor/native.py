"""Build the corroborated-actor notebook and play the registered fresh pairs on Linux."""
from pathlib import Path
from runpy import run_path
import json
import platform
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from trials import BENCH, STUDY, load, trials

CASES=(
    ("may21","2031-05-21","painted-launch-may21-v1",("revised","parent")),
    ("june7","2031-06-07","painted-actor-june7-v1",("revised","parent")),
    ("june18","2031-06-18","painted-actor-june18-v1",("parent","revised")),
)
SIZES=((960,720),(864,648),(944,704))


def native(root):
    parent,trial=root/"parent",root/"candidate"
    prepare=run_path(str(BENCH/"submission-output/public-roster/hosted-linux/prepare.py"))
    prepare["stage"](parent,notebook_release={**load(HERE.parent/"package.json"),
        "release":"verified-flap-response"},keep_source_archive=True)
    (parent/"installed").symlink_to(parent/"source",target_is_directory=True)
    sdk=parent/"kit"
    built=run_path(str(HERE/"build.py"))["build"](parent/"practice-source.tar.gz",sdk,trial)
    if built!=load(HERE/"package.json"):
        raise ValueError("Ubuntu did not reproduce the frozen participant")
    stage=run_path(str(STUDY/"stage.py"))["stage"]
    for case,viewport in zip(CASES,SIZES,strict=True):
        stage(sdk,root/("kit-"+case[0]),*viewport)
    trials(root,parent,trial,CASES,study=HERE)
    out=root/"reader-evidence"
    out.mkdir()
    folders=[f"{case[0]}-{role}" for case in CASES for role in ("parent","revised")]
    archive=run_path(str(STUDY.parent/"court-and-opening/pack_cameras.py"))["pack"](
        root,out/"established-actor-ubuntu.tar.gz",folders)
    (out/"environment.json").write_text(json.dumps(dict(platform=platform.platform(),python=sys.version,
        package=built,archive=archive),indent=2)+"\n")
    for name in folders:
        r=load(root/name/"practice.json")
        if r["steps"]!=149 or any(r[k] for k in ("dropped","refused","agent_errors")):
            raise ValueError(f"Incomplete organizer run in {name}")


if __name__=="__main__":
    native(Path(sys.argv[1]).resolve())
