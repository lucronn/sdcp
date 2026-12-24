"""Audit the two startup paths using actual pictures, acknowledged clicks and clocks."""
from argparse import ArgumentParser
import json
from pathlib import Path
from statistics import median
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from measure_buttons import opening,registered_case,read
from audit_camera import inventory

CASES=read(HERE/"cases.json")


def measure(root):
    labels={**read(HERE.parent.parent/"headings.json"),**read(HERE.parent/"headings.json"),
            **read(HERE/"headings.json")}
    pins=read(HERE/"builds.json")
    records={}
    for case,(mode,_,_,_,roles) in CASES.items():
        records[case]={}
        for role in roles:
            folder=root/(case+"-"+role)
            row=registered_case(folder,mode,role,labels,pins)
            row["first_reply"]=opening(folder,"Hard Mode" if "hard" in mode else "Easy Mode")
            records[case][role]=row
        prev,new=records[case]["previous"],records[case]["trial"]
        assert (prev["opening"],prev["seed"])==(new["opening"],new["seed"])
    for a,b in (("november-easy","november-hard"),("repair-easy","repair-hard")):
        assert records[a]["trial"]["seed"]==records[b]["trial"]["seed"]
        assert records[a]["trial"]["opening"]==records[b]["trial"]["opening"]
    medians={role:median(pair[role]["first_reply"]["relay_ms"] for pair in records.values()) for role in pins}
    good=[case for case,pair in records.items() if (v:=pair["trial"])["first_reply"]["correct"]
          and v["completed"] is not None and v["first_reply"]["next_frame"]==8]
    ambiguous=records["repeat-first"]["trial"]
    second=next((q for q in ambiguous["rounds"] if q["level"]==2),{})
    first=next((q for q in ambiguous["rounds"] if q["level"]==1),{})
    withheld=(ambiguous["completed"]==1 and bool(first.get("cues")) and len(second.get("cues",[]))==1
              and first["cues"][0]["pads"]==second["cues"][0]["pads"] and not second["answers"]
              and ambiguous.get("last_pending") is None)
    formats=set()
    repair=True
    for case in ("repair-easy","repair-hard"):
        rec=records[case]["trial"]
        repair &= rec["completed"] is not None and rec["completed"]>=3
        formats.update(r["format"] for r in rec["rounds"] if r["completed"])
    repair &= {"full replay","single addition"}<=formats
    return dict(cases=records,first_reply_medians_ms=medians,full_openings=good,withheld=withheld,
                repair_both=repair,all_registered_checks=len(good)==5 and withheld and repair
                and medians["trial"]<=.85*medians["previous"])


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("records",type=Path)
    cli.add_argument("--host",choices=("mac","ubuntu"),default="mac")
    cli.add_argument("--sheet",type=Path)
    cli.add_argument("--write",action="store_true")
    a=cli.parse_args()
    if a.sheet:
        print("\n".join(inventory(sorted(a.records.iterdir()),a.sheet)))
    else:
        data=measure(a.records)
        path=HERE/("results-"+a.host+".json")
        if a.write: path.write_text(json.dumps(data,indent=2)+"\n")
        else: assert read(path)==json.loads(json.dumps(data))
        print({k:v for k,v in data.items() if k!="cases"})
