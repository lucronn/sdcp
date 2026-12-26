"""Apply the registered cash, reserve and shield requirements to the two new flights."""
from argparse import ArgumentParser
import json
from pathlib import Path
from flight_pair import read


def evaluate(root):
    cases={c:read(root/(c+".json")) for c in ("g","h")}
    arms={}
    for role in ("selected","trial"):
        runs=[pair[role] for pair in cases.values()]
        amounts=[r["best_cash"] for r in runs]
        arms[role]=dict(best_cash=sum(amounts) if all(type(v) is int for v in amounts) else None,
                        reserve_losses=sum(r["reserve_losses"] for r in runs),
                        pickups=sum(len(r["confirmed_shields"]) for r in runs))
    common=[]
    extra_pickup=False
    for case,pair in cases.items():
        a,b=pair["selected"],pair["trial"]
        extra_pickup |= len(b["confirmed_shields"])>len(a["confirmed_shields"])
        for old in a["confirmed_shields"]:
            for new in b["confirmed_shields"]:
                if old["position"]!=new["position"]:
                    continue
                def first_appearance(run,event):
                    return next(v["first"] for v in run["appearances"] if event["frame"] in v["confirmed_ring_frames"])
                first=first_appearance(a,old)
                if first==first_appearance(b,new) and (pair["first_changed_picture"] is None or first< pair["first_changed_picture"]):
                    common.append(dict(case=case,position=old["position"],selected=old["seconds"],trial=new["seconds"],
                                       earlier_frames=old["frame"]-new["frame"]))
    a,b=arms["selected"],arms["trial"]
    checks=dict(full_pairs=all(p["comparable"] for p in cases.values()),
                five_percent_more_cash=a["best_cash"] is not None and b["best_cash"] is not None and b["best_cash"]*100>=a["best_cash"]*105,
                no_extra_lost_ships=b["reserve_losses"]<=a["reserve_losses"],
                additional_or_earlier_shield=extra_pickup or any(c["earlier_frames"]>=4 for c in common))
    return dict(held_out=arms,checks=checks,shared_shields=common,qualifies_for_wider_test=all(checks.values()))


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("results",type=Path)
    cli.add_argument("output",type=Path)
    a=cli.parse_args()
    record=evaluate(a.results)
    a.output.write_text(json.dumps(record,indent=2)+"\n")
    print(record)
