"""Replay the opening through its first turn, replacing only the keyboard instructions."""
from argparse import ArgumentParser
from itertools import permutations
from pathlib import Path
from runpy import run_path
import sys

from play import BENCH, DIRECTIONS, HERE, ORIGINAL, read, save

sys.path.insert(0,str(BENCH/"unfamiliar-paddle"))
from camera_replay import camera_turns, participant

def examples():
    keys="bcmp"
    for permutation in permutations(keys):
        pairs=list(zip(DIRECTIONS,permutation,strict=True))
        table="Turn using "+", ".join(f"{d}={k}" for d,k in pairs)+"."
        yield "table",table,permutation
        spoken="To steer, "+", ".join(f"tap {k} to go {d}" for d,k in reversed(pairs))+"."
        yield "sentence",spoken,permutation
    for name, text in (
        ("incomplete","Turn using right=b, up=m, down=c."),
        ("conflict","Turn using right=b, down=c, left=m, up=p. Turn using right=c, down=b, left=m, up=p."),
        ("repeated","Turn using right=b, down=b, left=m, up=p."),
        ("negated","Never turn using right=b, down=c, left=m, up=p."),
        ("camera","Turn the camera using right=b, down=c, left=m, up=p."),
    ):
        yield name,text,None
    yield "legacy-wasd","Use WASD to turn. Movement continues.",tuple("dsaw")

def check(game, package, kit, output, *, pin=HERE/"release.json", extended=False):
    sys.path[:0]=[str(kit),str(package/"installed")]
    from kaggle_evaluation.gga_gateway import _parse_action
    output.mkdir(parents=True)
    book=package/"sdcp-contest.ipynb"
    with participant(package/"installed",kit,book,output/"server") as (client,identity):
        assert identity==read(pin)["notebook"]
        prefix=[]
        for row, context, obs, tools, original in camera_turns(game,read(game/"practice.json")["steps"],client.serialize_request):
            prefix.append((obs,tools,context,row))
            if row["tool"]=="press_key":
                break
            assert row["tool"]=="skip"
        assert prefix[-1][3]["tool"]=="press_key" and len(prefix)>1
        index=ORIGINAL.index(prefix[-1][3]["params"]["key"])
        first_brief=prefix[0][0]["info"]["controls"]
        def answer(brief):
            actions=[]
            for obs, tools, _, _ in prefix:
                args=dict(observation=dict(obs,info=dict(obs["info"],controls=brief)),tools=tools)
                reply=client.send("predict",client.serialize_request("predict",args))
                assert not (reply.get("meta") or {}).get("error")
                actions.append(list(_parse_action(reply)))
            return actions
        original=[[r["tool"],r["params"]] for _,_,_,r in prefix]
        assert answer(first_brief)==original
        verdicts=[]
        variants=list(examples())
        if extended:
            variants.extend(run_path(str(HERE/"scope/cases.py"))["extra"]())
        for style,brief,keys in variants:
            expected=["press_key",{"key":keys[index]}] if keys else ["skip",{}]
            actions=answer(brief)
            verdicts.append(dict(style=style,controls=brief,prior_turns_match=actions[:-1]==original[:-1],
                                 expected=expected,actual=actions[-1],correct=actions==original[:-1]+[expected]))
            if extended:
                wanted=original[:-1]+[expected]
                verdicts[-1]["first_difference"]=next((dict(frame=prefix[i][3]["frame"],expected=x,actual=y)
                    for i,(x,y) in enumerate(zip(wanted,actions,strict=True)) if x!=y),None)
        assert answer(first_brief)==original
    data=dict(notebook=identity,source_requests=[c["wire_sha256"] for _,_,c,_ in prefix],
              frame=prefix[-1][3]["frame"],picture=prefix[-1][3]["image_sha256"],reference=original[-1],
              directions=list(DIRECTIONS),rows=verdicts,passed=all(r["correct"] for r in verdicts))
    save(output/"result.json",data)
    print(len(verdicts),sum(r["correct"] for r in verdicts),"first turn",data["frame"],data["reference"])
    if not data["passed"]:
        raise SystemExit(1)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for name in ("game","package","kit","output"):
        p.add_argument(name,type=lambda s:Path(s).resolve())
    p.add_argument("--release",type=Path,default=HERE/"release.json")
    p.add_argument("--extended",action="store_true")
    a=p.parse_args()
    check(a.game,a.package,a.kit,a.output,pin=a.release,extended=a.extended)
