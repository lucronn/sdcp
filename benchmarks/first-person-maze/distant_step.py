"""Measure the disputed straight walk on three columns of the original April camera."""
from argparse import ArgumentParser
import json
from pathlib import Path

import numpy as np

from survey_review import command, photo


def journal(root):
    packets = json.loads((root/"pictures.json").read_bytes())
    turns = [json.loads(line) for line in (root/"turns.jsonl").read_bytes().splitlines()]
    moves = {t["frame"]:(t["tool"],t["params"]) for t in turns}
    frames = {round(s*20):k for p in packets for s,k in p["recent"]}
    for t,p in zip(turns,packets,strict=True):
        assert t["image_sha256"] == frames[t["frame"]] == p["image"]
    return packets, turns, moves, frames


def compare(left,right):
    result={}
    for title,a,b in zip(("controls","pictures"),journal(left)[2:],journal(right)[2:],strict=True):
        shared=sorted(a.keys() & b.keys())
        changed=next((f for f in shared if a[f]!=b[f]),None)
        result[title]={"shared":len(shared),"matching":sum(a[f]==b[f] for f in shared),
                       "first_changed_seconds":changed/20 if changed else None,
                       "missing_earlier":sorted(b.keys()-a.keys()),"missing_revised":sorted(a.keys()-b.keys())}
        if title=="controls" and changed:
            result[title]["earlier"],result[title]["revised"]=a[changed],b[changed]
    return result


def inspect_april(root):
    packets,turns,_,frames=journal(root)
    start=next(i for i,t in enumerate(turns) if t["seconds"]==35.4)
    stop=next(i for i in range(start+1,len(turns)) if turns[i]["tool"]!="skip")
    assert command(turns[start])==("w",8)
    ack=turns[start+1]["previous"]
    assert ack["ok"] and ack["tool"]=="sequence" and not ack.get("replaced")
    held=[r["held"]["keys"] for r in packets[start:stop+1]]
    assert ["w"] in held and all(keys in ([],["w"]) for keys in held)
    initial=turns[start]["frame"]
    final=turns[stop]["frame"]
    samples=[]
    for tick in range(initial,final+1):
        key=frames[tick]
        with photo(root,key) as im:
            rgb=np.asarray(im).astype(np.int16)
        columns=rgb[380:680,[494,500,506]]
        floor=np.all(np.abs(columns[1:]-220)<=17,axis=2)
        assert floor.any(axis=0).all()
        samples.append({"seconds":tick/20,"jpeg":key,"wall_pixels":(1+floor.argmax(axis=0)).tolist(),
                        "horizon_colors":columns[0].tolist()})
    assert all(s["horizon_colors"]==samples[0]["horizon_colors"] for s in samples)
    for heights in zip(*(s["wall_pixels"] for s in samples),strict=True):
        assert list(heights)==sorted(heights) and len(set(heights))>=4
    return {"decision_seconds":turns[start]["seconds"],"next_decision_with_keys":turns[stop]["seconds"],
            "acknowledged_frame":ack["run_frame"],"keys_held_at_organizer_decisions":held,"frames":samples}


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("earlier",type=Path)
    cli.add_argument("revised",type=Path,nargs="?")
    cli.add_argument("--april",action="store_true")
    args=cli.parse_args()
    result={}
    if args.april:
        result["original_walk"]=inspect_april(args.earlier)
    if args.revised:
        result["matched_recordings"]=compare(args.earlier,args.revised)
    print(json.dumps(result,indent=2))
