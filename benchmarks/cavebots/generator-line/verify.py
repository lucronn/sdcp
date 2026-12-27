"""Verify game clocks, returned controls, displayed offers and independent post-Q balances."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from PIL import Image

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"first-visible-offer"))
from score import CASES as OLD_CASES, score, turn
# The parent experiment also has a practice.py but no play.py.
from play import CASES


def original(folder, row, filename):
    data=(folder/filename).read_bytes()
    if sha256(data).hexdigest()!=row["image_sha256"]:
        raise ValueError(f"Decision picture changed: {filename}")
    return data


def verify(folder, pin, case, labels):
    from cave_practice import read_scene, cave_number
    from cave_excavation import applied
    OLD_CASES[case]=CASES[case]
    rows,summary=score(folder,pin,case)
    legacy=summary.pop("purchases")
    summary["legacy_recognized_purchases"]=len(legacy)
    by_frame={r["frame"]:r for r in rows}
    purchases=[]
    orders=json.loads((folder/"orders.json").read_bytes())
    assert [o["frame"] for o in orders]==[r["frame"] for r in rows if turn(r)==["press_key",{"key":"q"}]]
    for order in orders:
        f=order["frame"]
        data=original(folder,by_frame[f],f"order-{f}.jpg")
        digest=sha256(data).hexdigest()
        # Menu transcriptions are external evaluation data keyed to the original picture.
        # They are never available to either playing notebook.
        label=labels[digest]
        assert label["point"]==order["point"]
        recipe=label["recipe"]
        cost={"power":(0,1,6),"smelter":(3,2,5)}[recipe]
        scene,image,hud=read_scene(data)
        before=[cave_number(hud,x) for x in (123,416,749)]
        assert scene=="battle" and before==[order["energy"],order["iron"],order["stone"]]
        assert all(a>=b for a,b in zip(before,cost))
        end=order.get("changed_frame")
        paid=False
        balance=None
        if end is not None:
            assert end in by_frame and f<end<=f+32
            for n in range(f+4,end+1,4):
                receipt=by_frame[n]["previous"]
                assert applied(receipt,"press_key" if n==f+4 else "skip",n-4,n)
                if n==f+4:
                    assert receipt["run_frame"]==order["run_frame"]
            after=original(folder,by_frame[end],f"counter-{end}.jpg")
            scene,_,hud=read_scene(after)
            balance=cave_number(hud,749)
            assert scene=="battle" and balance==order["stone_after"]
            paid=balance==before[2]-cost[2]
        purchases.append(dict(frame=f,seconds=f/20,photo=digest,point=order["point"],recipe=recipe,
            inventory=before,delivered_frame=order.get("run_frame"),changed_frame=end,
            stone_after=balance,confirmed=paid))
    summary.update(purchases=purchases,paid=sum(o["confirmed"] for o in purchases),
                   unconfirmed_q=sum(not o["confirmed"] for o in purchases))
    return rows,summary


def evaluate(root, pins, labels, case):
    parent="parent" if case=="april" else "selected"
    x,old=verify(root/case/parent,pins["later" if case=="april" else "scheduled"]["parent"],case,labels)
    y,new=verify(root/case/"trial",pins["later" if case=="april" else "scheduled"]["notebook"],case,labels)
    assert old["seed"]==new["seed"]
    pairs=list(zip(x,y,strict=True))
    changes=[(a,b) for a,b in pairs if turn(a)!=turn(b)]
    images=[a["frame"] for a,b in pairs if a["image_sha256"]!=b["image_sha256"]]
    first=None
    if changes:
        a,b=changes[0]
        first=dict(frame=a["frame"],parent=turn(a),trial=turn(b),common_picture=a["image_sha256"]==b["image_sha256"])
    return dict(case=case,date=CASES[case][0],salt=CASES[case][1],parent=old,trial=new,
                different_controls=len(changes),different_pictures=len(images),first_changed_move=first,
                first_changed_picture=next(iter(images),None))


def qualification(cases):
    april=cases["april"]
    old=april["parent"]["paid"]
    new=april["trial"]["purchases"]
    repair=any(q["point"]==[172,284] and q["confirmed"] and q["stone_after"]==q["inventory"][2]-6 for q in new)
    comparisons={}
    for key in ("july","august"):
        a,b=(cases[key][x] for x in ("parent","trial"))
        comparisons[key]=dict(buildings=b["paid"]-a["paid"],digs=b["excavated"]-a["excavated"],
                              battle_s=b["battle_s"]-a["battle_s"],unconfirmed_q=b["unconfirmed_q"]-a["unconfirmed_q"])
    rows=list(comparisons.values())
    passes=(repair and all(r["buildings"]>=0 and r["digs"]>=0 and r["battle_s"]>=-.2
                          and r["unconfirmed_q"]<=0 for r in rows) and any(r["buildings"]>0 or r["digs"]>0 for r in rows))
    return dict(development_site_paid=repair,development_building_change=sum(q["confirmed"] for q in new)-old,
                fresh_deltas=comparisons,qualifies_for_further_testing=passes)


if __name__=="__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "source", "pins", "labels"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--cases", choices=tuple(CASES), nargs="+", default=list(CASES))
    parser.add_argument("--single-role", choices=("parent", "selected", "trial"),
                        help="Score just one completed game on the specified case")
    args = parser.parse_args()
    root, source, pinfile, labelsfile = args.root, args.source, args.pins, args.labels
    sys.path.insert(0,str(source))
    pins=json.loads(pinfile.read_bytes())
    labels=json.loads(labelsfile.read_bytes())
    if args.single_role:
        if len(args.cases) != 1:
            parser.error("--single-role requires exactly one case")
        case, = args.cases
        control = "parent" if case == "april" else "selected"
        if args.single_role not in (control, "trial"):
            parser.error(f"{case} uses {control} and trial")
        pair = pins["later" if case == "april" else "scheduled"]
        pin = pair["notebook" if args.single_role == "trial" else "parent"]
        _, result = verify(root/case/args.single_role, pin, case, labels)
    else:
        cases={k:evaluate(root,pins,labels,k) for k in args.cases}
        result={"cases": cases}
        if {"april", "july", "august"} <= cases.keys():
            result["qualification"] = qualification(cases)
    print(json.dumps(result, indent=2))
