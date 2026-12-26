"""Play three visually identical warehouses with changing physical controls on one listener."""
from argparse import ArgumentParser
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
CRATES = STUDY.parents[2]
BENCH = CRATES.parent
MIXED = BENCH / "mixed-practice-roster"
CASES = {"room-a":"ordinary", "room-b":"both", "room-c":"horizontal"}


def read(path):
    return json.loads(path.read_bytes())


def stage(kit, dest):
    fixture = run_path(str(CRATES / "pictured-movement/play.py"))
    for module in ("gga", "kaggle_evaluation"):
        shutil.copytree(kit/module,dest/module,ignore=shutil.ignore_patterns("__pycache__"))
    registry = {}
    for room, case in CASES.items():
        with TemporaryDirectory(dir=dest) as temp:
            source = Path(temp)
            fixture["install"](source, case)
            entry = read(source/"games.json")["games"]["board-1"]
            registry[room] = dict(entry,entry=room+"/index.html")
            (dest/"assets").mkdir(exist_ok=True)
            shutil.move(source/"assets/board-1",dest/"assets"/room)
    assert len({entry["controls"] for entry in registry.values()}) == 1
    (dest/"games.json").write_text(json.dumps(dict(default_minutes=.25,default_viewport=[1050,880],games=registry)))


def play(package, kit, output):
    sys.path.insert(0,str(MIXED))
    mixed = run_path(str(MIXED/"play.py"))
    mixed["play"](package/"installed",kit,package/"sdcp-contest.ipynb",output,
                  games=",".join(CASES),anonymous=set(CASES),minutes=.25,day=date(2030,4,18),
                  seed_salt="same-warehouse-three-mappings",record_listener=True)


def retain(root):
    with tarfile.open(root/"changed-controls.tar.gz","w:gz",compresslevel=3) as tar:
        for role in ("selected","candidate"):
            base=root/role
            for name in ("episode-camera.json","practice.json","gga_run_details.json",
                         "submission.parquet","notebook/listening.json"):
                p=base/name
                if p.exists():
                    tar.add(p,arcname=role+"/"+name)
            for room in CASES:
                for name in ("practice.json","turns.jsonl","pictures.json","pictures","camera-requests.jsonl"):
                    rel=f"games/{room}/{name}"
                    if (base/rel).exists():
                        tar.add(base/rel,arcname=role+"/"+rel)


def compare(kit, selected, candidate, root):
    root.mkdir(parents=True)
    stage(kit,root/"kit")
    try:
        for role, package in (("selected",selected),("candidate",candidate)):
            pin=read((CRATES/"pictured-movement" if role=="selected" else STUDY)/"release.json")["notebook"]
            assert sha256((package/"sdcp-contest.ipynb").read_bytes()).hexdigest()==pin
            with (root/(role+".log")).open("x") as log:
                subprocess.run([sys.executable,__file__,"play",package,root/"kit",root/role],
                               stdout=log,stderr=subprocess.STDOUT,check=True)
            print(role,"completed",flush=True)
    finally:
        retain(root)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="mode",required=True)
    for mode, names in (("play",("package","kit","output")),("compare",("kit","selected","candidate","root"))):
        q=sub.add_parser(mode)
        for n in names:
            q.add_argument(n,type=lambda text:Path(text).resolve())
    args=vars(p.parse_args())
    mode=args.pop("mode")
    (play if mode=="play" else compare)(**args)
