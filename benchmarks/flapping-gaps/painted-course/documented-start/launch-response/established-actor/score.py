"""Read all scores on the original cameras outside the corroborated-actor notebook."""
from pathlib import Path
import json
import sys
from native import CASES, HERE, BENCH, load
from ubuntu_scores import references
from audit import score, split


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
            pair.append(score(p,refs,serialize))
        a,b=pair
        if a[0]["seed"]!=b[0]["seed"] or a[2][1]!=b[2][1]:
            raise ValueError(f"Opening differs on {name}")
        result[name]={"parent":a[0],"revised":b[0],"first_different_action":split(a,b),"opening_jpeg":a[2][1]}
    return result


if __name__=="__main__":
    root,sdk,old_linux,old_mac=map(Path,sys.argv[1:])
    print(json.dumps(audit(root,sdk,references(old_linux,old_mac),CASES),indent=2))
