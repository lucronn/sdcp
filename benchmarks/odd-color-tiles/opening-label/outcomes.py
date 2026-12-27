"""Verify the delivered opening click, first visible grid and subsequent distinct tile choices."""
from collections import Counter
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

from opening_courses import CASES,HERE,PARENT
sys.path.insert(0,str(PARENT))
from audit import audit
from square_evidence import square_grid,verify


def read_photo(folder,key):
    data=(folder/"pictures"/(key+".jpg")).read_bytes()
    assert sha256(data).hexdigest()==key
    return Image.open(BytesIO(data)).convert("RGB")


def segments(mask):
    return np.flatnonzero(np.diff(np.r_[False,mask,False])).reshape(-1,2)


def primary_bounds(image):
    white=np.asarray(image.convert("L"))>160
    bands=segments(white.sum(axis=1)>image.width*.25)
    found=[]
    for t,b in bands:
        if not 16<=b-t<=image.height*.13:
            continue
        solid=white[t+(b-t)//4]
        for l,r in segments(solid):
            if r-l>image.width*.24 and 2.5*(b-t)<r-l:
                found.append([int(l),int(t),int(r),int(b)])
    return found[0] if len(found)==1 else None


def opening(folder,turns,pictures):
    pre=turns[0]["image_sha256"]
    image=read_photo(folder,pre)
    bounds=primary_bounds(image)
    frame_hashes={round(s*20):key for camera in pictures for s,key in camera["recent"]}
    clicks=[i for i,t in enumerate(turns) if t["tool"]=="click"]
    evidence={"first_image":pre,"pictured_primary_bounds":bounds,"confirmed":False}
    if not clicks or bounds is None:
        return evidence
    i=clicks[0]
    turn=turns[i]
    if i+1==len(turns) or turn["image_sha256"]!=pre or square_grid(image) is not None:
        return evidence
    ack=turns[i+1]["previous"]
    left,top,right,bottom=bounds
    x,y=turn["params"]["x"],turn["params"]["y"]
    evidence.update(first_click=turn["params"],decision_frame=turn["frame"],applied_frame=ack.get("run_frame"))
    if not (ack.get("ok") and ack.get("tool")=="click" and left<x<right and top<y<bottom):
        return evidence
    stop=turns[clicks[1]]["frame"] if len(clicks)>1 else turns[-1]["frame"]
    for frame in range(ack["run_frame"],min(stop,ack["run_frame"]+40)+1):
        key=frame_hashes.get(frame)
        if key and key!=pre and square_grid(read_photo(folder,key)) is not None:
            evidence.update(confirmed=True,first_grid_frame=frame,first_grid_image=key,first_grid_s=frame/20)
            break
    return evidence


def grade(folder,case,role):
    run=audit(folder,case,role,package=HERE if role=="revised" else PARENT,conditions=CASES[case])
    turns=[json.loads(line) for line in (folder/"turns.jsonl").read_bytes().splitlines()]
    pictures=json.loads((folder/"pictures.json").read_bytes())
    first=opening(folder,turns,pictures)
    checks=verify(folder)["checks"]
    if first["confirmed"]:
        assert checks and checks[0]["frame"]==first["decision_frame"]
        assert checks[0]["outcome"]=="outside verified grid"
        checks[0]["outcome"]="opened pictured game"
    return {**run,"opening":first,"checks":checks,"outcomes":dict(Counter(c["outcome"] for c in checks)),
            "final_image":turns[-1]["image_sha256"]}


def score(root):
    results={}
    for case in CASES:
        for role in ("first","revised"):
            name=role+"-"+case
            results[name]=grade(root/name,case,role)
        assert results["first-"+case]["seed"]==results["revised-"+case]["seed"]
    return results


def pack(root,output):
    ring=PARENT.parent/"ring-stacking"
    sys.path.insert(0,str(ring))
    add=run_path(str(ring/"archives.py"))["add_game"]
    expected=score(root)
    with tarfile.open(output,"x:gz",compresslevel=3) as archive:
        for name in expected:
            add(archive,name,root/name)
    with TemporaryDirectory() as temp,tarfile.open(output) as archive:
        archive.extractall(temp,filter="data")
        assert score(Path(temp))==expected
    return expected


if __name__=="__main__":
    root=Path(sys.argv[1])
    print(json.dumps(score(root) if len(sys.argv)==2 else pack(root,Path(sys.argv[2])),indent=2))
