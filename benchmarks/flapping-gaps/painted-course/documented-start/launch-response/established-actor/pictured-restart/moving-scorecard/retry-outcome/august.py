"""Recheck the two August recordings after changing the scorecard word spacing."""
from hashlib import sha256
from pathlib import Path
import json
import sys
from prior import BENCH,HERE,load


def check(cameras,kit,package,out):
    sys.path[:0]=[str(kit),str(package/"installed"),str(BENCH/"unfamiliar-paddle")]
    from camera_replay import participant,camera_turns
    from kaggle_evaluation.gga_gateway import _parse_action
    out.mkdir()
    results={}
    for name in ("aug3","aug15"):
        folder=cameras/(name+"-revised")
        if load(folder/"practice.json")["notebook_sha256"]!=load(HERE.parent/"package.json")["notebook"]:
            raise ValueError("Unexpected August recording")
        matched=0
        first=None
        order=sha256()
        with participant(package/"installed",kit,package/"sdcp-contest.ipynb",out/name) as (client,identity):
            if identity!=load(HERE/"package.json")["notebook"]:raise ValueError("Unexpected candidate")
            for turn,context,_,_,req in camera_turns(folder,224,client.serialize_request):
                order.update(bytes.fromhex(context["wire_sha256"]))
                response=client.send("predict",req)
                if (response.get("meta") or {}).get("error"):raise ValueError("Prediction failed")
                action=list(_parse_action(response))
                if action==[turn["tool"],turn["params"]]:
                    matched+=1
                elif first is None:
                    first=dict(frame=turn["frame"],previous=[turn["tool"],turn["params"]],revised=action,jpeg=turn["image_sha256"])
        results[name]=dict(requests=224,matching_actions=matched,first_difference=first,ordered_wire_digest=order.hexdigest())
    return results


if __name__=="__main__":
    print(json.dumps(check(*map(Path,sys.argv[1:])),indent=2))
