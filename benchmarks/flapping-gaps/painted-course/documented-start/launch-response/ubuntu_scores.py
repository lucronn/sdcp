"""Count the April 30 pair using reference digit photographs already transcribed on Ubuntu."""
from pathlib import Path
from hashlib import sha256
import json
import sys
from trials import BENCH, HERE, STUDY, load

sys.path.insert(0,str(STUDY))
from audit import frames,score,split,templates
from counter import digit


def references(old_linux, old_mac):
    refs = templates(old_mac)
    pictures = frames(old_linux/"april8-shared-start")
    for number,example in load(HERE.parent/"ubuntu-counter.json").items():
        key=pictures[example["frame"]]
        jpg=(old_linux/"april8-shared-start"/"pictures"/(key+".jpg")).read_bytes()
        if key!=example["jpeg"] or sha256(jpg).hexdigest()!=key:
            raise ValueError("Mismatched Ubuntu reference")
        mask,=digit(jpg)
        refs[int(number)] = mask
    return refs


def verify(camera, old_linux, old_mac, sdk):
    sys.path[:0] = [str(sdk),str(BENCH/"unfamiliar-paddle")]
    from kaggle_evaluation.core.relay import Client
    refs=references(old_linux,old_mac)
    serialize=Client("127.0.0.1").serialize_request
    results=[]
    for role,study in (("parent",HERE.parent),("revised",HERE)):
        path=camera/("april30-"+role)
        record=load(path/"practice.json")
        if (record["practice_date"],record["practice_seed_salt"],record["notebook_sha256"]) != (
                "2031-04-30","painted-course-april30-v1",load(study/"package.json")["notebook"]):
            raise ValueError("Mismatched Ubuntu participant or course")
        results.append(score(path,refs,serialize))
    a,b=results
    if a[0]["seed"]!=b[0]["seed"] or a[2][1]!=b[2][1]:
        raise ValueError("Ubuntu opening or seed differs")
    return {"parent":a[0],"revised":b[0],"opening_jpeg":a[2][1],"first_different_action":split(a,b)}


if __name__ == "__main__":
    print(json.dumps(verify(*map(Path,sys.argv[1:])),indent=2))
