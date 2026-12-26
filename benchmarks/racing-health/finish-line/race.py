"""Play, archive and replay a time-limited Off Line race through the public organizer."""
from argparse import ArgumentParser
from hashlib import sha256
import json
import os
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys
import tarfile

HERE=Path(__file__).resolve().parent
BENCH=HERE.parents[1]
ROLES=("release","trial")
FILES=("practice.json","gga_run_details.json","submission.parquet","turns.jsonl","packets.jsonl","last-hud.json",
       "last-hud.jpg","race-peak.jpg","notebook/listening.json")


def read(path):
    return json.loads(path.read_bytes())


def save(path,value):
    path.write_text(json.dumps(value,indent=2)+"\n")


def stage(root, local):
    if local:
        previous, candidate, kit = local
        root.mkdir(parents=True)
    else:
        tool=run_path(str(BENCH/"submission-output/public-roster/hosted-linux/prepare.py"))
        previous=root/"baseline-package"
        tool["stage"](previous,notebook_release=read(HERE/"release.json"),keep_source_archive=True)
        run_path(str(BENCH/"four-in-a-row/build.py"))["install_helpers"](previous)
        (previous/"installed").symlink_to(previous/"source",target_is_directory=True)
        kit=previous/"kit"
        candidate=root/"candidate-package"
        scripts=HERE.parent/"racing-side-clearance"
        sys.path.insert(0,str(scripts))
        pack=run_path(str(scripts/"release_package.py"))["package"]
        built=pack(previous/"practice-source.tar.gz",kit,candidate,study=HERE,test_pattern="test_race_finish.py")
        if built!=read(HERE/"package.json"):
            raise ValueError("Native notebook build differs from the frozen entrant")
    if not local or (root/"kit").resolve()!=kit:
        (root/"kit").symlink_to(kit,target_is_directory=True)
    for role, package in zip(ROLES,(previous,candidate),strict=True):
        pins=read(HERE/"builds.json")[role]
        book=package/"sdcp-contest.ipynb"
        source=package/"installed"
        if sha256(book.read_bytes()).hexdigest()!=pins["notebook"] or sha256((source/"agent.py").read_bytes()).hexdigest()!=pins["agent"]:
            raise ValueError("Wrong participant in "+role)
        (root/role).symlink_to(source,target_is_directory=True)
        (root/(role+".ipynb")).symlink_to(book)


def play(root,case,role):
    seed,seconds,_=read(HERE/"courses.json")[case]
    runner=run_path(str(HERE.parent/"steering-timeline/run.py"))
    runner["SEEDS"][case]=seed
    runner["game"](root,case,role,minutes=seconds/60,seed=seed)


def score(root,case,role):
    sys.path[:0]=[str(root/role),str(root/"kit")]
    from agent import track_image
    from race_score import read_race_score, read_racing_line
    replay=run_path(str(HERE.parent/"steering-timeline/observe.py"))["inspect"]
    race=root/(case+"-"+role)
    result=replay(race,role,builds=read(HERE/"builds.json"),include_crashes=True)
    practice=read(race/"practice.json")
    turns=[json.loads(line) for line in (race/"turns.jsonl").read_bytes().splitlines()]
    packets=[json.loads(line) for line in (race/"packets.jsonl").read_bytes().splitlines()]
    seed,seconds,_=read(HERE/"courses.json")[case]
    if result["course"]!=(seed or "stock") or abs(practice["game_s"]-seconds)>.0001:
        raise ValueError("Organizer clock or course differs from registration")
    counts=practice["racing"]
    collection={}
    start=round(seconds*20)-32
    last={}
    ticks={}
    for packet in packets:
        if abs(packet["elapsed_s"]+packet["info"]["remaining_s"]-seconds)>.005:
            raise ValueError("Wrong remaining clock in the actual camera")
        for t,k in packet.get("history",[])+packet["frames"]:
            frame=round(t*20)
            ticks[frame]=k
            if frame<start: continue
            if k not in collection:
                raw=(race/"pictures"/(k+".jpg")).read_bytes()
                board=track_image(raw)
                scene,points=read_race_score(board)
                line=read_racing_line(board) if scene=="racing" else None
                collection[k]=(scene,points,line)
            last[frame]=[k,*collection[k]]
    cards=[]
    for c in result["native_crashes"]:
        raw=(race/"pictures"/(c["image"]+".jpg")).read_bytes()
        scene, points=read_race_score(track_image(raw))
        cards.append(dict(frame=c["frame"],picture=c["image"],value=points))
    best=counts["best_visible"]
    summary=dict(role=role,case=case,course=result["course"],seconds=practice["game_s"],
                 notebook=practice["notebook_sha256"],complete=result["complete"],
                 reproduced=result["matched"],turns=result["turns"],pictures=result["native_frames"],drawn=result["drawn"],
                 colors=result["counts"],final=result["final"],best=best,crashes=cards,raw=result["raw"],saved=result["saved"],
                 final_frame=turns[-1]["frame"],final_picture=result["final_image"],last_frames=last,
                 received=sum(bool(t["previous"] and t["previous"].get("ok")) for t in turns))
    if result["matched"]!=len(turns):
        raise ValueError("Fresh participant replay disagrees with the original actions")
    return summary


def archive(root,case,roles,evidence):
    name=case if len(roles)==2 else case+"-"+roles[0]
    dest=evidence/(name+".tar.gz")
    seen={}
    with tarfile.open(dest,"x:gz",compresslevel=2) as tar:
        for role in roles:
            race=root/(case+"-"+role)
            fixed=[race/key for key in FILES if (race/key).is_file()]
            for f in [*fixed,*sorted((race/"pictures").glob("*.jpg"))]:
                rel=f.relative_to(root).as_posix()
                if f.parent.name=="pictures" and f.name in seen:
                    member=tarfile.TarInfo(rel)
                    member.type=tarfile.LNKTYPE
                    member.linkname=seen[f.name];tar.addfile(member)
                else:
                    tar.add(f,arcname=rel,recursive=False)
                    if f.parent.name=="pictures":seen[f.name]=rel


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("root",type=lambda p:Path(p).resolve())
    cli.add_argument("case",choices=read(HERE/"courses.json"))
    cli.add_argument("--role",choices=ROLES)
    cli.add_argument("--local",nargs=3,type=lambda p:Path(p).resolve(),metavar=("BASE","TRIAL","KIT"))
    cli.add_argument("--play",choices=ROLES)
    cli.add_argument("--score",choices=ROLES)
    a=cli.parse_args()
    if a.play:
        play(a.root,a.case,a.play)
    elif a.score:
        result=score(a.root,a.case,a.score)
        save(a.root/"evidence"/(a.score+".json"),result)
        print(a.case,a.score,{k:result[k] for k in ("turns","pictures","complete","best","final","raw","saved")})
    else:
        stage(a.root,a.local)
        evidence=a.root/"evidence";evidence.mkdir()
        first=read(HERE/"courses.json")[a.case][2]
        roles=[a.role] if a.role else [first,next(r for r in ROLES if r!=first)]
        for role in roles:
            subprocess.run([sys.executable,__file__,a.root,a.case,"--play",role],check=True)
        archive(a.root,a.case,roles,evidence)
        for role in roles:
            subprocess.run([sys.executable,__file__,a.root,a.case,"--score",role],check=True)
