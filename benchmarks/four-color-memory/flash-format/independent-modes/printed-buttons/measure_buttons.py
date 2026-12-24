"""Measure native opening clocks and audit each round against the original camera."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from audit_camera import inside, inventory, menu_boxes, pad_boxes, read, registered_case

CASES = read(HERE/"cases.json")
FRESH = tuple(case for case,settings in CASES.items() if len(settings[4])==3)


def opening(folder, expected):
    packets = read(folder/"pictures.json")
    key = packets[0]["recent"][0][1]
    picture = folder/"pictures"/(key+".jpg")
    assert sha256(picture.read_bytes()).hexdigest()==key
    with Image.open(picture) as image:
        pads = pad_boxes(image)
        boxes = menu_boxes(image,min(b[1] for b in pads.values() if b))
    turns = [json.loads(line) for line in (folder/"turns.jsonl").read_bytes().splitlines()]
    first,second = turns[:2]
    assert first["frame"]==4 and first["image_sha256"]==packets[0]["image"]
    ack = second["previous"]
    clicked = (first["tool"]=="click" and ack.get("tool")=="click" and ack.get("ok") is True
               and not any(ack.get(k) for k in ("error","dropped","replaced","notice"))
               and first["frame"] < ack["run_frame"] <= second["frame"]
               and inside(first["params"],boxes[expected]))
    return dict(relay_ms=first["relay_ms"],next_frame=second["frame"],opening=key,tool=first["tool"],
                point=first["params"],ack=ack,bounds=boxes[expected],requested=expected,correct=clicked)


def report(root):
    labels = {**read(HERE.parent/"headings.json"),**read(HERE/"headings.json")}
    builds = read(HERE/"builds.json")
    records = {}
    for case,(mode,_,_,_,roles) in CASES.items():
        group = {}
        for role in roles:
            folder = root/(case+"-"+role)
            record = registered_case(folder,mode,role,labels,builds)
            expected = "Hard Mode" if "hard" in mode else "Easy Mode"
            record["first_reply"] = opening(folder,expected)
            group[role] = record
        assert len({(rec["seed"],rec["opening"]) for rec in group.values()})==1
        records[case] = group
    for first,second in ((FRESH[0],FRESH[1]),(FRESH[2],FRESH[3]),("repair-easy","repair-hard")):
        a,b = records[first]["trial"],records[second]["trial"]
        assert (a["opening"],a["seed"])==(b["opening"],b["seed"])
    active = FRESH+("repair-easy","repair-hard")
    good = [case for case in active if (r:=records[case]["trial"])["first_reply"]["correct"]
            and r["first_reply"]["next_frame"]==8 and r["completed"] is not None]
    times = {role:median(records[case][role]["first_reply"]["relay_ms"] for case in FRESH)
             for role in ("selected","previous","trial")}
    rounds = {case:records[case]["trial"]["completed"] for case in FRESH}
    formats = {round_["format"] for case in FRESH for round_ in records[case]["trial"]["rounds"]
               if round_["completed"]}
    ambiguous = records["repeat-first"]["trial"]
    second = next((q for q in ambiguous["rounds"] if q["level"]==2),{})
    first = next((q for q in ambiguous["rounds"] if q["level"]==1),{})
    repeated = bool(first.get("cues") and len(second.get("cues",[]))==1
                    and first["cues"][0]["pads"]==second["cues"][0]["pads"])
    safe = repeated and ambiguous["completed"]==1 and not second.get("answers") and ambiguous.get("last_pending") is None
    clipped = records["clipped"]["trial"]
    still = clipped["completed"]==0 and not clipped.get("actions") and clipped.get("last_pending") is None
    return dict(cases=records,full_openings=good,first_reply_medians_ms=times,
                opening_target_met=len(good)==len(active) and times["trial"]<=.75*times["previous"] and safe and still,
                clipped_withheld=still,repeated_opening_withheld=safe,trial_rounds=rounds,
                presentations=sorted(formats),gameplay_target_met=
                all(n is not None and n>=3 for n in rounds.values())
                and {"full replay","single addition"}<=formats)


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("--host",choices=("mac","ubuntu"),default="mac")
    parser.add_argument("--sheet",type=Path)
    parser.add_argument("--write",action="store_true")
    args=parser.parse_args()
    if args.sheet:
        print("\n".join(inventory(sorted(args.root.iterdir()),args.sheet)))
    else:
        result=report(args.root)
        target=HERE/("results-"+args.host+".json")
        if args.write:
            target.write_text(json.dumps(result,indent=2)+"\n")
        else:
            assert read(target)==json.loads(json.dumps(result))
        print({k:v for k,v in result.items() if k!="cases"})
