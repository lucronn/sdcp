"""Reconstruct every organizer decision and read each participant's pictured score."""
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image
from independent_score import reference, read_score

HERE=Path(__file__).resolve().parent
BENCH=HERE.parents[1]

# The centered Score: N counter has the same camera-space type on this
# fixture's viewports. Learn its five printed digits from labelled pilot
# pictures, outside the participant. All testing uses frozen templates.
DIGITS={0:4,1:276,2:360,3:460,4:516}


def printed_counter(raw):
    with Image.open(BytesIO(raw)) as im:
        x=im.width//2
        patch=np.asarray(im.crop((x-90,19,x+90,47)).convert("RGB"))
    dark=patch.max(axis=2)<70
    border=dark.mean(axis=1)>.8
    return dark[:,117:141],border


def digit_templates(folder):
    steps={p["frame"]:p["image"] for p in json.loads((folder/"pictures.json").read_bytes())}
    return {n:printed_counter((folder/"pictures"/(steps[t]+".jpg")).read_bytes())[0] for n,t in DIGITS.items()}


def fixed_counter(folder,refs):
    packets=json.loads((folder/"pictures.json").read_bytes())
    frames={round(t*20):key for p in packets for t,key in p["recent"]}
    useful=np.logical_or.reduce(list(refs.values()))
    changes=[]
    cache={}
    unknown=0
    for tick,key in sorted(frames.items()):
        if key not in cache:
            raw=(folder/"pictures"/(key+".jpg")).read_bytes()
            if sha256(raw).hexdigest()!=key: raise ValueError("Camera digest mismatch")
            seen,border=printed_counter(raw)
            area=useful & ~border[:,None]
            fits=sorted(((seen[area]!=ref[area]).mean(),n) for n,ref in refs.items())
            cache[key]=fits[0][1] if fits[0][0]<.2 and fits[1][0]-fits[0][0]>.045 else None
        value=cache[key]
        if value is None:
            unknown+=1
        elif not changes or changes[-1]["score"]!=value:
            changes.append(dict(frame=tick,seconds=tick/20,score=value,jpeg=key))
    return dict(peak=max((r["score"] for r in changes),default=None),
                changes=changes,camera_frames=len(frames),unreadable=unknown)


def recount(root,kit,roles):
    sys.path[:0]=[str(kit),str(BENCH/"unfamiliar-paddle")]
    from camera_replay import camera_turns
    from kaggle_evaluation.core.relay import Client
    serialize=Client("127.0.0.1").serialize_request
    references=reference(root/"independent-pilot")
    digits=digit_templates(root/"dev-3")
    results={}
    for role,folder in roles.items():
        path=root/folder
        summary=json.loads((path/"practice.json").read_bytes())
        book=json.loads((path/"notebook/listening.json").read_bytes())["notebook_sha256"]
        scores=(read_score(path,references) if ("independent" in role or "transfer" in role)
                else fixed_counter(path,digits))
        turns=[t for t,*_ in camera_turns(path,summary["steps"],serialize)]
        # A score increase must appear in order within each life. A zero can
        # mark the start of a new life. Every counted gate has a camera digest.
        prev=0
        for row in scores["changes"]:
            if row["score"] not in (0,prev+1):
                raise ValueError(f"Unexplained score change in {role}: {prev} to {row['score']}")
            prev=row["score"]
        results[role]={**scores,"steps":len(turns),"book":book,"seed":summary["seed"],
                       "actions":dict(Counter(t["tool"] for t in turns)),
                       "failures":{k:summary[k] for k in ("agent_errors","refused","dropped")}}
    return results


if __name__=="__main__":
    from argparse import ArgumentParser
    cli=ArgumentParser(description=__doc__)
    for name in ("root","kit","roles","output"):cli.add_argument(name,type=Path)
    a=cli.parse_args()
    roles=json.loads(a.roles.read_bytes())
    a.output.write_text(json.dumps(recount(a.root,a.kit,roles),indent=2)+"\n")
