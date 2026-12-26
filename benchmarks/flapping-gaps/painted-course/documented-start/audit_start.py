"""Reconcile the extra start-key flights against their matched selected runs."""
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from audit import read, score, split, templates


def audit_start(root,kit):
    sys.path[:0]=[str(kit),str(HERE.parents[2]/"unfamiliar-paddle")]
    from kaggle_evaluation.core.relay import Client
    serialize=Client("127.0.0.1").serialize_request
    refs=templates(root)
    pins=read(HERE.parent/"players.json")
    pins["shared-start"]=read(HERE/"package.json")["notebook"]
    output={}
    for case,day in (("april8","08"),("april19","19"),("april30","30")):
        pair={}
        for role in ("selected","shared-start"):
            folder=root/f"{case}-{role}"
            meta=read(folder/"practice.json")
            if (meta["practice_date"],meta["practice_seed_salt"],meta["notebook_sha256"]) != (
                    f"2031-04-{day}",f"painted-course-{case}-v1",pins[role]):
                raise ValueError(f"Wrong recording or notebook in {folder.name}")
            pair[role]=score(folder,refs,serialize)
        old,new=pair.values()
        if old[0]["seed"]!=new[0]["seed"] or old[2][1]!=new[2][1]:
            raise ValueError(f"Pair has a different seed or opening in {case}")
        output[case]={k:v[0] for k,v in pair.items()}
        output[case]["first_different_action"]=split(old,new)
    return output


if __name__=="__main__":
    print(json.dumps(audit_start(*map(Path,sys.argv[1:])),indent=2))
