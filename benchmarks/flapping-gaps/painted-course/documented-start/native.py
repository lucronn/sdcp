"""Rebuild both experiments and play the April 8 pair on the Ubuntu organizer."""
import json
from pathlib import Path
import platform
from runpy import run_path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
STUDY=HERE.parent
BENCH=STUDY.parents[1]


def native(root):
    root.mkdir()
    parent=root/"previous"
    release=STUDY.parent/"court-and-opening/flap-window/native-print/shared-reader"
    pins=json.loads((release/"package.json").read_bytes())
    prepare=run_path(str(BENCH/"submission-output/public-roster/hosted-linux/prepare.py"))
    prepare["stage"](parent,notebook_release={**pins,"release":"shared-flight-labels"},keep_source_archive=True)
    sdk=parent/"kit"
    source=parent/"practice-source.tar.gz"
    for study,name in ((STUDY,"candidate"),(HERE,"shared-start")):
        result=run_path(str(study/"build.py"))["build"](source,sdk,root/name)
        if result!=json.loads((study/"package.json").read_bytes()):
            raise ValueError(f"Native build differed from the frozen {name} participant")
        source=root/name/"practice-source.tar.gz"
    fixture=root/"kit-april8"
    run_path(str(STUDY/"stage.py"))["stage"](sdk,fixture,880,660)
    folders=[]
    for role,book in (("selected",parent/"sdcp-contest.ipynb"),("shared-start",root/"shared-start/sdcp-contest.ipynb")):
        name="april8-"+role
        subprocess.run([sys.executable,BENCH/"unfamiliar-paddle/play.py",parent/"source",fixture,book,
                        root/name,"course","--day","2031-04-08","--seed-salt","painted-course-april8-v1",
                        "--minutes",".5"],check=True)
        folders.append(name)
    out=root/"reader-evidence"
    out.mkdir()
    info=run_path(str(STUDY.parent/"court-and-opening/pack_cameras.py"))["pack"](root,out/"painted-ubuntu.tar.gz",folders)
    (out/"native.json").write_text(json.dumps({"archive":info,"python":sys.version,"platform":platform.platform()},indent=2)+"\n")
    for name in folders:
        game=json.loads((root/name/"practice.json").read_bytes())
        if game["steps"]!=149 or any(game[k] for k in ("refused","dropped","agent_errors")):
            raise ValueError(f"Incomplete Ubuntu game in {name}. Camera retained.")


if __name__=="__main__":
    native(Path(sys.argv[1]).resolve())
