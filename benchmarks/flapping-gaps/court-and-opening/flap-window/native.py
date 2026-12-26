"""Rebuild the participant on Ubuntu and replay the two previously missed courses."""
from pathlib import Path
from runpy import run_path
import json
import subprocess
import sys

HERE=Path(__file__).resolve().parent
BENCH=HERE.parents[2]
build=run_path(str(HERE/"build.py"))["build"]


def native(root, *, parent_study=HERE.parent, trial_study=HERE, release="pictured-flight-courts", builder=build):
    root.mkdir()
    parent=root/"previous"
    pins=json.loads((parent_study/"package.json").read_bytes())
    pins["release"]=release
    run_path(str(BENCH/"submission-output/public-roster/hosted-linux/prepare.py"))["stage"](
        parent,notebook_release=pins,keep_source_archive=True)
    kit=parent/"kit"
    trial=root/"candidate"
    result=builder(parent/"practice-source.tar.gz",kit,trial)
    if result!=json.loads((trial_study/"package.json").read_bytes()):
        raise ValueError("The rebuilt notebook differs from the frozen participant")
    prepare=run_path(str(HERE.parents[1]/"prepare.py"))["prepare"]
    repair=run_path(str(HERE.parents[1]/"repair_restart.py"))["repair"]
    pairs=set()
    incomplete=[]
    for case in json.loads((HERE/"cases.json").read_bytes()):
        name=case["name"]
        if name not in ("third-author","last-author"):
            continue
        original=root/(name+"-original")
        fixture=root/(name+"-kit")
        prepare("dev",kit,original,*case["viewport"])
        repair(original,fixture)
        for suffix,code,book in (("before",parent/"source",parent/"sdcp-contest.ipynb"),
                                 ("after",trial/"installed",trial/"sdcp-contest.ipynb")):
            role=name+"-"+suffix
            dest=root/role
            subprocess.run([sys.executable,BENCH/"unfamiliar-paddle/play.py",code,fixture,book,dest,"course",
                            "--minutes",".5","--day",case["day"],"--seed-salt",case["salt"]],check=True)
            result=json.loads((dest/"practice.json").read_bytes())
            if result["steps"]!=149 or any(result[k] for k in ("agent_errors","refused","dropped")):
                incomplete.append(role)
            pairs.add(role)
    pack=run_path(str(HERE.parent/"pack_cameras.py"))["pack"]
    pack(root,root/"linux-flap-window.tar.gz",pairs)
    if incomplete:
        raise ValueError("Incomplete Linux matches (recordings retained): "+", ".join(incomplete))


if __name__=="__main__":
    native(Path(sys.argv[1]).resolve())
