"""Store the new organizer records, reusing exact JPEGs from the preceding release."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
from runpy import run_path
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
PARENT=HERE.parent
STUDIES=(PARENT,HERE)
sys.path.insert(0,str(PARENT))
from compare import compare

FILES=("pictures.json","camera-requests.jsonl","turns.jsonl","practice.json","submission.parquet")


def courses():
    return [c["name"] for c in json.loads((HERE.parents[1]/"cases.json").read_bytes())]


def previous_folder(name):
    return name if name=="endurance-new" else name+"-after"


def pack(previous,trial,dest):
    count=0
    with tarfile.open(dest,"x:gz",compresslevel=3) as bundle:
        for name in [*courses(),"endurance-new"]:
            folder=trial/name
            old=previous/previous_folder(name)/"pictures"
            for jpg in sorted((folder/"pictures").glob("*.jpg")):
                source=old/jpg.name
                if source.exists() and (os.path.samefile(source,jpg) or source.read_bytes()==jpg.read_bytes()):
                    continue
                if sha256(jpg.read_bytes()).hexdigest()!=jpg.stem:
                    raise ValueError("Modified camera file")
                bundle.add(jpg,arcname=name+"/pictures/"+jpg.name)
                count+=1
            for file in FILES:
                bundle.add(folder/file,arcname=name+"/"+file)
            identity=json.loads((folder/"notebook/listening.json").read_bytes())["notebook_sha256"]
            info=tarfile.TarInfo(name+"/notebook/listening.json")
            data=json.dumps({"notebook_sha256":identity}).encode()
            info.size=len(data)
            bundle.addfile(info,BytesIO(data))
    return {"new_jpegs":count,"bytes":dest.stat().st_size}


def connect(root,previous,trial):
    root.mkdir()
    for name in ("dev-3","independent-pilot","endurance-calibration"):
        (root/name).symlink_to(previous/name)
    (root/"endurance-previous").symlink_to(previous/"endurance-new")
    (root/"endurance-new").symlink_to(trial/"endurance-new")
    for name in courses():
        (root/(name+"-before")).symlink_to(previous/previous_folder(name))
        (root/(name+"-after")).symlink_to(trial/name)


def measure(root,kit):
    return {"courses":compare(root,kit,studies=STUDIES),
            "endurance":run_path(str(PARENT/"endurance.py"))["check"](root,kit,studies=STUDIES)}


def recount(parent_archive,delta,kit):
    pins=json.loads((PARENT/"archives.json").read_bytes())["files"]
    if sha256(parent_archive.read_bytes()).hexdigest()!=pins["native-print-cameras.tar.gz"]["sha256"]:
        raise ValueError("Incorrect parent archive")
    with TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        previous,trial,records=(tmp/name for name in ("previous","trial","records"))
        for path,directory in ((parent_archive,previous),(delta,trial)):
            with tarfile.open(path) as bundle:
                bundle.extractall(directory,filter="data")
        for name in [*courses(),"endurance-new"]:
            dest=trial/name/"pictures"
            dest.mkdir(exist_ok=True)
            for jpg in (previous/previous_folder(name)/"pictures").glob("*.jpg"):
                if not (dest/jpg.name).exists():
                    os.link(jpg,dest/jpg.name)
        connect(records,previous,trial)
        measured=measure(records,kit)
    if measured!=json.loads((HERE/"results.json").read_bytes()):
        raise ValueError("Camera archive differs from the published results")
    return {"matched_courses":len(measured["courses"]["courses"]),"endurance_peak":measured["endurance"]["trial"]["peak"]}


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest="command",required=True)
    for name,fields in (("pack",("previous","trial","dest")),("measure",("records","kit")),
                        ("recount",("parent_archive","delta","kit")),("connect",("records","previous","trial"))):
        child=sub.add_parser(name)
        for field in fields:child.add_argument(field,type=lambda v:Path(v).resolve())
    args=cli.parse_args()
    if args.command=="pack":
        result=pack(args.previous,args.trial,args.dest)
    elif args.command=="connect":
        connect(args.records,args.previous,args.trial)
        result={"linked":True}
    else:
        result=measure(args.records,args.kit) if args.command=="measure" else recount(args.parent_archive,args.delta,args.kit)
    print(json.dumps(result,indent=2))
