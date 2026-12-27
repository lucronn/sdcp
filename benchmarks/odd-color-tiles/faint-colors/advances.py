"""Grade a delivered contact from the game's visible level, hearts and replacement board."""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import sys
import tarfile
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image
from faint_courses import BASE, CASES, COLOR, HERE
sys.path.insert(0,str(COLOR))
from audit import audit
from circle_evidence import groups, read


def header(image):
    rgb=np.asarray(image)
    height,width=rgb.shape[:2]
    margin=(rgb[:,width//50].min(axis=1)>245)&(rgb[:,width-1-width//50].min(axis=1)>245)
    starts=groups(margin,height//3)
    if len(starts)!=1 or not height*.03<starts[0][0]<height*.25:
        return None,None
    banner=rgb[:starts[0][0]]
    red=(banner[:,:,0]>150)&(banner[:,:,1]<80)&(banner[:,:,2]<80)
    hearts=groups(red.sum(axis=0)>2,6)
    if not 1<=len(hearts)<=3:
        return None,None
    letters=(banner.min(axis=2)>160)&(np.ptp(banner,axis=2)<45)
    return len(hearts),letters[:,int(width*.65):hearts[0][0]-5]


def transitions(folder):
    turns=[json.loads(line) for line in (folder/"turns.jsonl").read_bytes().splitlines()]
    pictures=json.loads((folder/"pictures.json").read_bytes())
    keys={k for packet in pictures for _,k in packet["recent"]}

    @lru_cache(maxsize=12)
    def picture(digest):
        data=(folder/"pictures"/(digest+".jpg")).read_bytes()
        assert sha256(data).hexdigest()==digest
        image=Image.open(BytesIO(data)).convert("RGB")
        count,level=header(image)
        return read(image),count,level

    hearts=Counter()
    for key in sorted(keys):
        _,count,_=picture(key)
        hearts["unreadable" if count is None else str(count)]+=1
    clicks=[i for i,t in enumerate(turns) if t["tool"]=="click"]
    checks=[]
    for order,i in enumerate(clicks):
        turn=turns[i]
        key=turn["image_sha256"]
        pre,before_lives,before_level=picture(key)
        check={"frame":turn["frame"],"image":key,"click":turn["params"],"outcome":"unconfirmed input"}
        checks.append(check)
        if i+1==len(turns):
            continue
        ack=turns[i+1]["previous"]
        if not (ack["ok"] and ack["tool"]=="click" and turn["frame"]<ack["run_frame"]<=turns[i+1]["frame"]):
            continue
        check["applied_frame"]=ack["run_frame"]
        check["outcome"]="outside a verified circle"
        if pre is None:
            continue
        x,y=turn["params"]["x"],turn["params"]["y"]
        hits=[j for j,(cx,cy,rx,ry) in enumerate(pre.circles) if ((x-cx)/rx)**2+((y-cy)/ry)**2<1]
        if len(hits)!=1:
            continue
        hit=hits[0]
        others=np.delete(pre.colors,hit,axis=0)
        common=np.median(others,axis=0).astype(int)
        color=pre.colors[hit]
        check.update(outcome="delivered contact, level unconfirmed",circle=hit,hearts=pre.hearts,
                     ordinary_rgb=common.tolist(),hit_rgb=color.tolist(),difference=int(max(abs(color-common))),
                     peer_spread=int(np.max(np.ptp(others,axis=0))))
        stop=clicks[order+1] if order+1<len(clicks) else len(turns)-1
        for j in range(i+1,stop+1):
            newkey=turns[j]["image_sha256"]
            post,after_lives,after_level=picture(newkey)
            if after_lives is None or newkey==key:
                continue
            if after_lives<pre.hearts:
                check.update(outcome="lost a life",post_image=newkey,post_frame=turns[j]["frame"])
                break
            if before_lives!=3 or after_lives!=3 or after_level.shape!=before_level.shape:
                continue
            changed=int(np.count_nonzero(before_level!=after_level))
            if post is None:
                if changed>=6 and newkey==turns[-1]["image_sha256"]:
                    check.update(outcome="changed final level without a board",post_image=newkey,
                                 post_frame=turns[j]["frame"],changed_level_pixels=changed)
                    break
                continue
            replacement=(pre.colors.shape!=post.colors.shape or np.max(abs(pre.colors-post.colors))>=2)
            if changed>=6 and replacement:
                check.update(outcome="confirmed advance",post_image=newkey,post_frame=turns[j]["frame"],changed_level_pixels=changed)
                break
    return {"checks":checks,"outcomes":dict(Counter(c["outcome"] for c in checks)),
            "hearts_per_unique_picture":dict(hearts),"first_image":turns[0]["image_sha256"],"last_image":turns[-1]["image_sha256"]}


def grade(root, cases=None):
    results={}
    for case,settings in (CASES if cases is None else cases).items():
        for role,pkg in (("selected",BASE),("revised",HERE)):
            name=role+"-"+case
            folder=root/name
            card=audit(folder,case,role,package=pkg,conditions=settings)
            visible=transitions(folder)
            assert len(visible["checks"])==card["actions"].get("click",0)
            results[name]={**card,**visible}
        before,after=(results[role+"-"+case] for role in ("selected","revised"))
        assert before["seed"]==after["seed"] and before["first_image"]==after["first_image"]
    return results


def pack(root,dest,cases=None):
    first=grade(root,cases)
    ring=COLOR.parent/"ring-stacking"
    sys.path.insert(0,str(ring))
    add=run_path(str(ring/"archives.py"))["add_game"]
    with tarfile.open(dest,"x:gz",compresslevel=3) as out:
        for name in first:
            add(out,name,root/name)
    with TemporaryDirectory() as tmp,tarfile.open(dest) as source:
        source.extractall(tmp,filter="data")
        assert grade(Path(tmp),cases)==first
    return first


if __name__=="__main__":
    from argparse import ArgumentParser
    from original_course import ORIGINAL
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("root",type=Path)
    cli.add_argument("archive",nargs="?",type=Path)
    modes=cli.add_mutually_exclusive_group()
    modes.add_argument("--original",action="store_true")
    modes.add_argument("--win-courses",action="store_true")
    opts=cli.parse_args()
    cases={"original":ORIGINAL} if opts.original else CASES
    if opts.win_courses:
        from faint_courses import WIN_COURSES
        cases=WIN_COURSES
    result=pack(opts.root,opts.archive,cases) if opts.archive else grade(opts.root,cases)
    print(json.dumps(result,indent=2))
