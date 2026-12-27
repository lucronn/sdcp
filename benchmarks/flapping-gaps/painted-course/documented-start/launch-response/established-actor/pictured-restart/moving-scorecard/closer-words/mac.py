"""Compare the neighboring printed words on the saved Mac course and live rerun."""
from pathlib import Path
import json
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from measure import decisions, load, normal_ink, score, split, templates


def compare(previous, revised, kit, old_mac, linux, book):
    sys.path.insert(0,str(kit))
    from kaggle_evaluation.core.relay import Client
    source=Client("127.0.0.1").serialize_request
    refs=templates(old_mac)
    for folder,study in ((previous,HERE.parent),(revised,HERE)):
        run=load(folder/"practice.json")
        if (run["notebook_sha256"],run["practice_date"],run["practice_seed_salt"])!=(
                load(study/"package.json")["notebook"],"2031-07-14","painted-title-july14-v1"):
            raise ValueError("Wrong Mac course or participant")
    a,b=score(previous,refs,source,60),score(revised,refs,source,60)
    if a[0]["seed"]!=b[0]["seed"] or a[2][1]!=b[2][1]:
        raise ValueError("Mismatched Mac openings")
    key=load(linux/"july2-revised/pictures.json")[-1]["image"]
    visual=normal_ink((linux/"july2-revised/pictures"/(key+".jpg")).read_bytes())
    return dict(parent=a[0],revised=b[0],first_different_action=split(a,b),
                recognition=decisions(revised,b[0],kit,book/"installed",visual,study=HERE),
                matching_pictures=sum(a[2][i]==key for i,key in b[2].items()))


if __name__=="__main__":
    print(json.dumps(compare(*map(Path,sys.argv[1:])),indent=2))
