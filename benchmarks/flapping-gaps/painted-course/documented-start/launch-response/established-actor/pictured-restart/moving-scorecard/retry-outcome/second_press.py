"""Locate the additional accepted press on the same Mac pictures after both players scored five."""
from pathlib import Path
import json
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from measure import load,score,split,templates


def compare(before,after,kit,old_mac):
    sys.path.insert(0,str(kit))
    from kaggle_evaluation.core.relay import Client
    serialize=Client("127.0.0.1").serialize_request
    refs=templates(old_mac)
    for folder,study in ((before,HERE.parent/"closer-words"),(after,HERE)):
        record=load(folder/"practice.json")
        if record["notebook_sha256"]!=load(study/"package.json")["notebook"]:
            raise ValueError("Unexpected notebook")
    a,b=score(before,refs,serialize,60),score(after,refs,serialize,60)
    diff=split(a,b)
    if a[0]["seed"]!=b[0]["seed"] or diff is None or not diff["earlier_cameras_match"]:
        raise ValueError("The real Mac flights differ before the input")
    frame=diff["decision"]
    previous=next(v for i,v in sorted(a[1].items(),reverse=True) if i<frame and v["tool"]!="skip")
    receipt=a[1][previous["frame"]+4]["previous"]
    outcome=b[1][frame+4]["previous"]
    if previous["params"]!={"key":"Space"} or not receipt["ok"] or not outcome["ok"]:
        raise ValueError("Missing accepted retry")
    return dict(previous_lives=[l["peak"] for l in a[0]["lives"]],revised_lives=[l["peak"] for l in b[0]["lives"]],
                first_different_action=diff,previous_press=previous["frame"],previous_receipt=receipt,
                additional_receipt=outcome,
                first_later_title=next((t["start"] for t in b[0]["titles"] if t["start"]>frame),None),
                first_later_counter=next((l["start"] for l in b[0]["lives"] if l["start"]>frame),None))


if __name__=="__main__":
    print(json.dumps(compare(*map(Path,sys.argv[1:])),indent=2))
