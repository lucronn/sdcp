"""Play out the four older courses where recorded-input replay first changed a flap."""
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
STUDY=HERE.parent
FLIGHT=STUDY.parent
WINDOW=FLIGHT/"court-and-opening/flap-window"
sys.path.insert(0,str(WINDOW.parent))
from scores import digit_templates,fixed_counter


def run(root,records,kit,trial=None):
    root.mkdir(exist_ok=True)
    prior=json.loads((STUDY/"earlier-results.json").read_bytes())
    changed={key.removesuffix("-after") for key,r in prior.items() if r["status"]=="different_action"}
    grouped={}
    sys.path[:0]=[str(kit),str(STUDY.parents[1]/"unfamiliar-paddle")]
    from camera_replay import camera_turns
    from kaggle_evaluation.core.relay import Client
    serialize=Client("127.0.0.1").serialize_request
    prints=digit_templates(records/"dev-3")
    check=lambda folder:json.loads((folder/"practice.json").read_bytes())
    for case in json.loads((WINDOW/"cases.json").read_bytes()):
        name=case["name"]
        if name not in changed:
            continue
        if case["kind"]!="repaired":
            raise ValueError("Expected an earlier repaired fixture")
        old=records/(name+"-after")
        new=root/("game-"+name)
        if not new.exists():
            if trial is None:
                raise ValueError(f"Missing recorded flight on {name}")
            fixture=root/(name+"-kit")
            if not fixture.exists():
                original=root/(name+"-original")
                run_path(str(FLIGHT/"prepare.py"))["prepare"]("dev",kit,original,*case["viewport"])
                run_path(str(FLIGHT/"repair_restart.py"))["repair"](original,fixture)
            args=[sys.executable,STUDY.parents[1]/"unfamiliar-paddle/play.py",trial/"installed",fixture,
                  trial/"sdcp-contest.ipynb",new,"course","--day",case["day"],"--seed-salt",case["salt"],
                  "--minutes",".5","--reuse-camera",old/"pictures"]
            with new.with_suffix(".log").open("x") as log:
                subprocess.run(args,check=True,stdout=log,stderr=subprocess.STDOUT)
        receipts=[check(p) for p in (old,new)]
        expected=[json.loads((STUDY/"players.json").read_bytes())["selected"],
                  json.loads((HERE/"package.json").read_bytes())["notebook"]]
        if ([v["notebook_sha256"] for v in receipts]!=expected or receipts[0]["seed"]!=receipts[1]["seed"]
                or any((v["practice_date"],v["practice_seed_salt"])!=(case["day"],case["salt"]) for v in receipts)):
            raise ValueError(f"Wrong seed, notebook or practice day on {name}")
        opening=[json.loads((p/"pictures.json").read_bytes())[0]["recent"][0][1] for p in (old,new)]
        if opening[0]!=opening[1]:
            raise ValueError(f"Opening images differ on {name}")
        result={}
        for path,receipt,role in zip((old,new),receipts,("selected","shared-start"),strict=True):
            points=fixed_counter(path,prints)
            turns=sum(1 for _ in camera_turns(path,receipt["steps"],serialize))
            result[role]={**points,"verified_turns":turns,"seed":receipt["seed"],
                          "failures":{k:receipt[k] for k in ("dropped","refused","agent_errors")}}
        grouped[name]=result
        print(name,[r["peak"] for r in result.values()],file=sys.stderr,flush=True)
    if set(grouped)!=changed:
        raise ValueError("Missing course")
    return grouped


if __name__=="__main__":
    print(json.dumps(run(*map(Path,sys.argv[1:])),indent=2))
