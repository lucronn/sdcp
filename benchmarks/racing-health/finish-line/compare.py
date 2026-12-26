"""Compare every recorded frame and the actual scheduled keys on both sides of the finish."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROLES=("release","trial")


def read(path):
    return json.loads(path.read_bytes())


def rows(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def ledgers(game):
    requests=rows(game/"packets.jsonl")
    turns=rows(game/"turns.jsonl")
    frames,actions,keys={}, {}, {}
    for packet,turn in zip(requests,turns,strict=True):
        f=packet["frame"]
        assert f==turn["frame"] and packet["image"]==turn["image_sha256"]
        actions[f]=[turn["tool"],turn["params"]]
        for t,key in packet["frames"]+packet.get("history",[]):
            tick=round(t*packet["info"]["fps"])
            assert frames.get(tick,key)==key
            frames[tick]=key
        cadence=packet["info"]["grid_frames"]
        for tick in range(f,f+cadence):
            active=[s["keys"] for s in packet["program"] if s["start_frame"]<=tick<s["end_frame"]]
            assert len(active)<=1
            keys[tick]=active[0] if active else []
    return frames,actions,keys


def off_stripe_by_time(colors,ending,through):
    late=sum(1 for tick,sample in ending.items() if int(tick)>through and sample[3]=="purple")
    return {"through_cutoff":colors.get("purple",0)-late,"after_cutoff":late}


def compare(case, games, scores):
    data={role:ledgers(games[role]) for role in ROLES}
    seed,seconds,_=read(HERE/"courses.json")[case]
    end=round(seconds*20)
    def difference(left,right):
        return next((f for f in sorted(left.keys()|right.keys()) if left.get(f)!=right.get(f)),None)
    def at(index):
        x,y=(data[k][index] for k in ROLES)
        return difference(x,y)
    first_picture,first_action,first_keys=(at(i) for i in range(3))
    through=end-30
    prefix_checks=[]
    for i,max_frame in enumerate((through+4,through,through+3)):
        a,b=(data[k][i] for k in ROLES)
        prefix_checks.append({f:v for f,v in a.items() if f<=max_frame}=={f:v for f,v in b.items() if f<=max_frame})
    roles={}
    for role in ROLES:
        r=scores[role]
        g=games[role]
        rec=read(g/"practice.json")
        picture=rec["practice_score"]["picture"]
        assert r["best"]==rec["practice_score"]["value"] and r["notebook"]==read(HERE/"builds.json")[role]["notebook"]
        assert picture and picture["score"]==r["best"] and data[role][0][picture["frame"]]==picture["sha256"]
        assert sha256((g/picture["image"]).read_bytes()).hexdigest()==picture["sha256"]
        assert r["final_picture"]==data[role][0][r["final_frame"]]
        assert r["final_picture"]==sha256((g/"pictures"/(r["final_picture"]+".jpg")).read_bytes()).hexdigest()
        assert r["course"]==(seed or "stock")
        roles[role]={k:r[k] for k in ("turns","drawn","pictures","complete","reproduced","received","colors","best","final",
                                      "crashes","final_frame","final_picture","last_confirmed_score","last_confirmed_frame","raw","saved")}
        roles[role]["peak_picture"]=picture
        roles[role]["off_stripe_frames"]=off_stripe_by_time(r["colors"],r["last_frames"],through)
        opening=rec["racing_opening"]
        for sample in (opening["menu"],opening["start"],*opening["samples"]):
            assert data[role][0][sample["frame"]]==sample["image_sha256"]
        roles[role]["layout"]=opening["layout_sha256"]
        roles[role]["practice_layout"]=rec.get("practice_racing_layout")
    contrast={}
    if first_action is not None:
        for role in ROLES:
            f,a,k=data[role]
            contrast[role]=dict(picture=f.get(first_action),reply=a.get(first_action),
                                scheduled_next=[k.get(t) for t in range(first_action+4, min(end,first_action+8))])
    c={"complete":all(r["complete"] for r in scores.values()),
       "all_recorded_replies_verified":all(r["received"]==r["turns"]-1 and r["reproduced"]==r["turns"] for r in scores.values()),
       "matched_before_horizon":all(prefix_checks),
       "same_opening_layout":roles["release"]["layout"]==roles["trial"]["layout"],
       "no_early_display_difference":first_picture is None or (first_action is not None and first_picture>=first_action+4),
       "no_extra_crash":len(roles["trial"]["crashes"])<=len(roles["release"]["crashes"]),
       "no_best_score_loss":roles["trial"]["best"]>=roles["release"]["best"]}
    return dict(case=case,seconds=seconds,course=seed or "stock",last_unchanged_horizon_through=through,
                first_different_request=first_action,first_different_accepted_key=first_keys,first_different_picture=first_picture,
                contrast=contrast,roles=roles,checks=c)


def qualify(native):
    evaluated=["stock","fresh-a","fresh-b","fresh-c","fresh-d"]
    if set(native)!={"development",*evaluated}:raise ValueError("Missing registered road")
    improved=[k for k in evaluated if native[k]["roles"]["trial"]["best"]>native[k]["roles"]["release"]["best"]]
    checks={key:all(native[name]["checks"][key] for name in evaluated) for key in native["stock"]["checks"]}
    checks["observed_competition_gain"]="stock" in improved or len(improved)>=2
    checks["distinct_layouts"]=len({native[k]["roles"]["release"]["layout"] for k in native})==len(native)
    return dict(checks=checks,improved=improved,eligible_for_stock_checks=all(checks.values()))


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("case")
    for name in (*ROLES,"release_score","trial_score","output"):cli.add_argument(name,type=Path)
    a=cli.parse_args()
    report=compare(a.case,{r:getattr(a,r) for r in ROLES},{r:read(getattr(a,r+"_score")) for r in ROLES})
    a.output.write_text(json.dumps(report,indent=2)+"\n")
    print(report["checks"])
