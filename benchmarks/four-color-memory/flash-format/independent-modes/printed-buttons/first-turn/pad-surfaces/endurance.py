"""Check the two-minute games with the same independent pixel and receipt scorer."""
from argparse import ArgumentParser
import json
from pathlib import Path

from compare import CASES, HERE, labels, opening, read, registered_case


def audit(root):
    games={}
    summaries={}
    builds=read(HERE/"builds.json")
    levels=labels()
    for case in ("november-easy","november-hard"):
        mode=CASES[case][0]
        group={}
        summary={}
        for role in ("previous","trial"):
            folder=root/(case+"-"+role)
            row=registered_case(folder,mode,role,levels,builds,seconds=120)
            row["first_reply"]=opening(folder,mode.title()+" Mode")
            advanced=[r for r in row["rounds"] if r["completed"]]
            longest=advanced[-1] if advanced else None
            group[role]=row
            summary[role]=dict(rounds=row["completed"],pictures=row["frames"],decisions=row["decisions"],
                               last_verified_cues=len(longest["cues"]) if longest else None,
                               last_verified_clicks=len(longest["answers"]) if longest else None)
        assert (group["previous"]["seed"],group["previous"]["opening"])==(group["trial"]["seed"],group["trial"]["opening"])
        games[case]=group
        summaries[case]=summary
    a,b=[row["trial"] for row in games.values()]
    assert (a["seed"],a["opening"])==(b["seed"],b["opening"])
    return dict(cases=games,summary=summaries,target_met=all(row["trial"]["first_reply"]["correct"]
                and row["trial"]["completed"] is not None and row["trial"]["completed"]>=12 for row in games.values()))


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("records",type=Path)
    cli.add_argument("--write",action="store_true")
    args=cli.parse_args()
    data=audit(args.records)
    target=HERE/"results-endurance.json"
    if args.write:
        target.write_text(json.dumps(data,indent=2)+"\n")
    else:
        assert read(target)==json.loads(json.dumps(data))
    print(data["summary"], "target", data["target_met"])
