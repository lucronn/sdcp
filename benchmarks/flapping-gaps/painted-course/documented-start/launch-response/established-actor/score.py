"""Read all scores on the original cameras outside the corroborated-actor notebook."""
from pathlib import Path
import json,re
import sys
from native import CASES, HERE, BENCH, load
from ubuntu_scores import references
from audit import score, split
from counter import title_ink


def returned_title(folder,timeline,numbers,turns):
    """A matched title after an accepted retry has no active score counter."""
    last=max(timeline)
    if numbers[last] is not None:
        return None
    final_read=max((i for i,n in numbers.items() if n is not None),default=0)
    if not final_read or last-final_read<20 or numbers.get(final_read-1)!=numbers[final_read]:
        return None
    first=final_read+1
    info=load(folder/"pictures.json")[0]["info"]
    binding=re.search(r"\bpress (\w+) to restart after game over\b",info["controls"],re.I)
    if not binding:
        return None
    command=next((turns[f] for f in sorted(turns,reverse=True)
                  if f<first and turns[f]["tool"]!="skip"),None)
    if (not command or command["tool"]!="press_key" or first-command["frame"]>2*command["grid_frames"]
            or command["params"].get("key","").lower()!=binding[1].lower()):
        return None
    receipt=turns.get(command["frame"]+command["grid_frames"],{}).get("previous",{})
    if (not receipt.get("ok") or receipt.get("tool")!="press_key"
            or not command["frame"]<=receipt.get("run_frame",-1)<=first):
        return None
    def ink(key):
        return title_ink((folder/"pictures"/(key+".jpg")).read_bytes())
    opening=timeline[min(timeline)]
    reference=ink(opening)
    if reference.sum()<200:
        return None
    overlaps={}
    for f in range(first,last+1):
        key=timeline[f]
        if key not in overlaps:
            image=ink(key)
            overlaps[key]=float((reference&image).sum()/(reference|image).sum())
            if overlaps[key]<=.95:
                return None
    return dict(first_frame=first,last_frame=last,frames=last-first+1,opening_jpeg=opening,
                first_jpeg=timeline[first],last_jpeg=timeline[last],minimum_ink_overlap=min(overlaps.values()),
                retry_key=command["params"]["key"],command_frame=command["frame"],receipt=receipt)


def audit(root,sdk,refs,cases):
    sys.path[:0]=[str(sdk),str(BENCH/"unfamiliar-paddle")]
    from kaggle_evaluation.core.relay import Client
    serialize=Client("127.0.0.1").serialize_request
    result={}
    for name,day,salt,_ in cases:
        pair=[]
        for role,study in (("parent",HERE.parent),("revised",HERE)):
            p=root/f"{name}-{role}"
            record=load(p/"practice.json")
            if (record["practice_date"],record["practice_seed_salt"],record["notebook_sha256"])!=(
                    day,salt,load(study/"package.json")["notebook"]):
                raise ValueError("Incompatible game or notebook")
            pair.append(score(p,refs,serialize,classify_tail=returned_title))
        a,b=pair
        if a[0]["seed"]!=b[0]["seed"] or a[2][1]!=b[2][1]:
            raise ValueError(f"Opening differs on {name}")
        result[name]={"parent":a[0],"revised":b[0],"first_different_action":split(a,b),"opening_jpeg":a[2][1]}
    return result


if __name__=="__main__":
    root,sdk,old_linux,old_mac=map(Path,sys.argv[1:])
    print(json.dumps(audit(root,sdk,references(old_linux,old_mac),CASES),indent=2))
