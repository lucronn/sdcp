"""Locate the first changed control on six earlier flights before their camera paths diverge."""
from pathlib import Path
import json
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from measure import BENCH,load,normal_ink,overlap


def compare(mac,linux,mac_ref,linux_ref,candidate,kit,output):
    sys.path[:0]=[str(kit),str(candidate/"installed"),str(BENCH/"unfamiliar-paddle")]
    from camera_replay import camera_turns,participant
    from kaggle_evaluation.gga_gateway import _parse_action
    output.mkdir()
    result={}
    for platform,root,example,names in (
            ("mac",mac,mac_ref,("april30","may9","may21")),
            ("ubuntu",linux,linux_ref,("may21","june7","june18"))):
        key=load(example/"pictures.json")[-1]["image"]
        heading=normal_ink((example/"pictures"/(key+".jpg")).read_bytes())
        for name in names:
            folder=root/(name+"-revised");count=load(folder/"practice.json")["steps"]
            if count!=149:raise ValueError("Expected a complete 30-second flight")
            first=None
            matched=0
            with participant(candidate/"installed",kit,candidate/"sdcp-contest.ipynb",output/(platform+"-"+name)) as (client,identity):
                if identity!=load(HERE/"package.json")["notebook"]:raise ValueError("Wrong notebook")
                for turn,_,obs,_,req in camera_turns(folder,count,client.serialize_request):
                    raw=client.send("predict",req)
                    if (raw.get("meta") or {}).get("error"):raise ValueError("Prediction failed")
                    action=list(_parse_action(raw))
                    if action!=[turn["tool"],turn["params"]]:
                        first=dict(frame=turn["frame"],previous=[turn["tool"],turn["params"]],revised=action,
                                   jpeg=turn["image_sha256"],independent_heading_overlap=overlap(normal_ink(obs["image"]),heading))
                        break
                    matched+=1
            result[platform+"-"+name]=dict(matching_prefix=matched,first_difference=first,original_requests=count)
    return result


if __name__=="__main__":
    print(json.dumps(compare(*map(Path,sys.argv[1:])),indent=2))
