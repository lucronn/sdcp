"""Check every actual camera picture and emitted input on the three disputed Mac flights."""
from pathlib import Path
import json,sys
from native import BENCH,HERE,STUDY,load
sys.path.insert(0,str(STUDY))
from audit import frames


def continuity(root,originals,sdk):
    sys.path[:0]=[str(sdk),str(BENCH/"unfamiliar-paddle")]
    from camera_replay import camera_turns
    from kaggle_evaluation.core.relay import Client
    serialize=Client("127.0.0.1").serialize_request
    result={}
    for name,baseline,manifest in (("may21","may21-parent",HERE.parents[1]),("may9","may9-revised",HERE.parent),
                                   ("april30","april30-revised",HERE.parent)):
        sides=[]
        for path,study in ((originals/baseline,manifest),(root/(name+"-revised"),HERE)):
            state=load(path/"practice.json");turns={}
            if state["notebook_sha256"]!=load(study/"package.json")["notebook"]:
                raise ValueError("Different notebook from the one recorded in the study")
            for turn,*_ in camera_turns(path,state["steps"],serialize):
                turns[turn["frame"]]=[turn["tool"],turn["params"]]
            sides.append((state,turns,frames(path)))
        a,b=sides
        if [a[0][k] for k in ("seed","practice_date","practice_seed_salt")] != [
                b[0][k] for k in ("seed","practice_date","practice_seed_salt")]:
            raise ValueError("Different course")
        if set(a[1])!=set(b[1]) or set(a[2])!=set(b[2]):
            raise ValueError("Different camera or input schedule")
        result[name]={"reference":a[0]["notebook_sha256"],"revised":b[0]["notebook_sha256"],
            "decisions":len(b[1]),"matching_decisions":sum(t==a[1][i] for i,t in b[1].items()),
            "pictures":len(b[2]),"matching_pictures":sum(k==a[2][i] for i,k in b[2].items())}
    return result


if __name__=="__main__":
    print(json.dumps(continuity(*map(Path,sys.argv[1:])),indent=2))
