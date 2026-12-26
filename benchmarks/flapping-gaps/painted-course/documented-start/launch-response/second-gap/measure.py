"""Compare the known loss and the look-ahead pilot on the same verified organizer requests."""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
STUDY=HERE.parents[2]
sys.path.insert(0,str(STUDY))
from audit import score,split,templates


def measure(root,kit,calibration=None):
    sys.path[:0]=[str(kit),str(STUDY.parents[1]/"unfamiliar-paddle")]
    from kaggle_evaluation.core.relay import Client
    refs=templates(calibration or root.parent)
    serialize=Client("127.0.0.1").serialize_request
    pair=[]
    for folder,pin in ((root/"may21-revised",json.loads((HERE.parent/"package.json").read_bytes())["notebook"]),
                       (root/"second-gap/may21",json.loads((HERE/"notebook.json").read_bytes())["notebook"])):
        r=json.loads((folder/"practice.json").read_bytes())
        if (r["practice_date"],r["practice_seed_salt"],r["notebook_sha256"])!=("2031-05-21","painted-launch-may21-v1",pin):
            raise ValueError("Different trial or participant")
        pair.append(score(folder,refs,serialize))
    a,b=pair
    if a[2][1]!=b[2][1] or a[0]["seed"]!=b[0]["seed"]:
        raise ValueError("Different initial course")
    return {"first-flap":a[0],"two-gate-pilot":b[0],"opening_jpeg":a[2][1],"first_different_action":split(a,b)}


if __name__=="__main__":
    print(json.dumps(measure(*map(Path,sys.argv[1:])),indent=2))
