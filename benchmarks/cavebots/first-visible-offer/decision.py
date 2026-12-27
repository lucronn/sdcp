"""Check the pictures and delivered pointer at the first revised March decision."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import tarfile

from score import read


def first_decision(parent, trial, source):
    sys.path.insert(0,str(source))
    from cave_practice import CAVE_RECIPES, CAVE_SITE, cave_number, cave_tooltip, read_scene

    film=trial/"first-offer"
    index=read(film/"frames.json")
    first=index["q_frame"]
    rows={r["frame"]:r for r in map(json.loads,(trial/"turns.jsonl").read_text().splitlines())}
    before=rows[first-4]
    q=rows[first]
    assert before["tool"]=="move" and q["tool"]=="press_key" and q["params"]=={"key":"q"}
    event=q["cave_build_offer"]
    point=tuple(event["point"])
    receipt=q["previous"]
    assert receipt["ok"] and receipt["tool"]=="move" and first-4<receipt["run_frame"]<=receipt["received_frame"]<=first
    parent_record=next(r for r in read(parent/"pictures.json") if r["frame"]==first)
    assert parent_record["held"]["pointer"]==[before["params"]["x"],before["params"]["y"]]
    photos={}
    with tarfile.open(fileobj=BytesIO(subprocess.check_output(["zstd","-dc",film/"pictures.tar.zst"]))) as archive:
        for entry in archive:
            if entry.isfile():
                photos[entry.name]=archive.extractfile(entry).read()
    pictures=[]
    for tick in (first-1,first):
        key=index["pictures"][str(tick)]
        assert key==dict(parent_record["recent"])[tick/q["fps"]]
        jpg=photos[key+".jpg"]
        assert sha256(jpg).hexdigest()==key and jpg==(parent/"pictures"/(key+".jpg")).read_bytes()
        assert tick>receipt["run_frame"]
        scene,image,hud=read_scene(jpg,resource_first=False)
        recipe=cave_tooltip(image,point,(64,56),CAVE_RECIPES)
        assert scene=="battle" and cave_tooltip(image,point,(8,34),CAVE_SITE)=="site" and recipe==event["recipe"]
        balances=[cave_number(hud,x) for x in (123,416,749)]
        assert balances==[event[k] for k in ("energy","iron","stone")]
        pictures.append({"frame":tick,"seconds":tick/q["fps"],"sha256":key,"recipe":recipe,"balances":balances})
    return {"requested_move":before["frame"],"move_ran":receipt["run_frame"],"move_received":receipt["received_frame"],
            "pointer":parent_record["held"]["pointer"],"normalized_offer":list(point),"common_pictures":pictures}


if __name__=="__main__":
    print(json.dumps(first_decision(*map(Path,sys.argv[1:])),indent=2))
