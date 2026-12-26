"""Recount the matched games and locate the first observed difference in input."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from scores import recount


def delay(turn):
    params=turn["params"]
    if turn["tool"]=="press_key" and params.get("key")=="Space":
        return 0
    elapsed=0
    for step in params.get("steps",[]):
        if "Space" in step.get("keys",[]):
            return elapsed
        elapsed+=step.get("duration_frames",0)
    return None


def first_difference(before,after):
    previous=list(map(json.loads,(before/"turns.jsonl").read_text().splitlines()))
    current=list(map(json.loads,(after/"turns.jsonl").read_text().splitlines()))
    for left,right in zip(previous,current,strict=True):
        same_picture=left["image_sha256"]==right["image_sha256"]
        if (left["tool"],left["params"])!=(right["tool"],right["params"]):
            return {"frame":left["frame"],"same_picture":same_picture,
                    "previous_delay":delay(left),"trial_delay":delay(right),
                    "previous":left["params"],"trial":right["params"]}
        if not same_picture:
            return {"frame":left["frame"],"same_picture":False}
    return None


def audit(root,kit,studies=(HERE.parent,HERE)):
    cases=json.loads((HERE/"cases.json").read_bytes())
    names=[c["name"]+ending for c in cases for ending in ("-before","-after")]
    records=recount(root,kit,{name:name for name in names})
    books=[json.loads((folder/"package.json").read_bytes())["notebook"] for folder in studies]
    table={}
    for case in cases:
        name=case["name"]
        before,after=(records[name+suffix] for suffix in ("-before","-after"))
        assert [before["book"],after["book"]]==books and before["seed"]==after["seed"]
        for suffix,row in (("-before",before),("-after",after)):
            practice=json.loads((root/(name+suffix)/"practice.json").read_bytes())
            assert [practice["practice_date"],practice["practice_seed_salt"]]==[case["day"],case["salt"]]
            first=json.loads((root/(name+suffix)/"pictures.json").read_bytes())[0]
            assert [first["info"]["width"],first["info"]["height"]]==case["viewport"]
            assert row["camera_frames"]==596 and row["steps"]==149 and not any(row["failures"].values())
            if row["unreadable"]:
                raise ValueError(f"{name}{suffix} has unreadable scoreboard frames")
        fix=name in ("third-author","last-author")
        target=3 if case["unseen"] or fix else before["peak"]
        table[name]={"previous":before["peak"],"trial":after["peak"],"target":target,
                     "passed":after["peak"]>=target,"unseen":case["unseen"],
                     "first_difference":first_difference(root/(name+"-before"),root/(name+"-after"))}
    return {"courses":table,"prior_passed":sum(r["peak"]>=3 for k,r in records.items() if k.endswith("-before")),
            "trial_passed":sum(r["peak"]>=3 for k,r in records.items() if k.endswith("-after")),
            "qualified":all(row["passed"] for row in table.values()),"games":records}

if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("records","kit","output"):cli.add_argument(name,type=Path)
    args=cli.parse_args()
    result=audit(args.records,args.kit)
    args.output.write_text(json.dumps(result,indent=2)+"\n")
