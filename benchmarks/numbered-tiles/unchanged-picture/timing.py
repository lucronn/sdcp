"""Measure complete participant decisions on the previously released organizer packets."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
from time import perf_counter_ns, thread_time_ns

HERE=Path(__file__).resolve().parent
BENCH=HERE.parents[1]
PARENT=BENCH/"submission-output/runner-and-fifteen"

def read(p):
    return json.loads(p.read_bytes())

def sample(host,role,source,kit,game,count=False):
    identity=read(HERE/"builds.json")[role]
    if sha256((source/"agent.py").read_bytes()).hexdigest()!=identity["agent"]:
        raise ValueError("Unexpected participant source")
    sys.path[:0]=[str(source),str(kit),str(BENCH/"unfamiliar-paddle")]
    import agent
    from gga.protocol import Observation
    from kaggle_evaluation.core.relay import Client
    from camera_replay import camera_turns
    name="mac-runner-first" if host=="mac" else "ubuntu-camera"
    original=read(PARENT/(name+".json"))["games"]["board"]
    win_frame=round(original["won_s"]*20)
    phases=("active","after_win")
    clocks={p:Counter() for p in phases}
    decodes=Counter()
    if count:
        decode=agent.game_thumbnail
        def observed_decode(*args,**kwargs):
            decodes[phase]+=1
            return decode(*args,**kwargs)
        agent.game_thumbnail=observed_decode
    player=agent.Agent()
    wire=sha256()
    previous=None
    for turn,ctx,fields,tools,_ in camera_turns(game,original["decisions"],Client("127.0.0.1").serialize_request):
        wire.update(bytes.fromhex(ctx["wire_sha256"]))
        phase="active" if turn["frame"]<=win_frame else "after_win"
        record=clocks[phase]
        fields["image"]=bytes(bytearray(fields["image"]))
        obs=Observation(**fields)
        record["identical"]+=int(previous==obs.image)
        previous=obs.image
        cpu=thread_time_ns()
        wall=perf_counter_ns()
        action=player.step(obs,tools)
        wall_elapsed=perf_counter_ns()-wall
        cpu_elapsed=thread_time_ns()-cpu
        if (action.tool,action.params)!=(turn["tool"],turn["params"]):
            raise ValueError(f"First differing decision at frame {turn['frame']}")
        record["decisions"]+=1
        record["cpu_ns"]+=cpu_elapsed
        record["wall_ns"]+=wall_elapsed
    assert wire.hexdigest()==original["requests_sha256"]
    if count:
        assert all(decodes[p]==clocks[p]["decisions"]-(clocks[p]["identical"] if role=="trial" else 0) for p in phases)
        return {"wire":wire.hexdigest(),"matched":sum(r["decisions"] for r in clocks.values()),
                "phases":{p:{"decisions":clocks[p]["decisions"],"identical":clocks[p]["identical"],
                             "decodes":decodes[p]} for p in phases},"first_solved_frame":win_frame}
    return {p:{k:r[k+"_ns"]/1e6 for k in ("cpu","wall")} for p,r in clocks.items()}

def measure(host,selected,trial,kit,game,out):
    def fresh(role,mode):
        source=selected if role=="selected" else trial
        cmd=[sys.executable,__file__,"sample",host,role,source,kit,game]
        if mode=="count": cmd.append("--count")
        return json.loads(subprocess.check_output(cmd))
    counts={role:fresh(role,"count") for role in ("selected","trial")}
    samples=[]
    for i in range(6):
        order=("trial","selected") if i%2 else ("selected","trial")
        for role in order:
            result=fresh(role,"time")
            result["total"]={k:result["active"][k]+result["after_win"][k] for k in ("cpu","wall")}
            samples.append({"pair":i+1,"role":role,"ms":result})
    medians={role:{part:{k:median(s["ms"][part][k] for s in samples if s["role"]==role)
                           for k in ("cpu","wall")} for part in ("active","after_win","total")}
             for role in counts}
    saved={part:1-medians["trial"][part]["cpu"]/medians["selected"][part]["cpu"] for part in medians["trial"]}
    document={"host":host,"counts":counts,"samples":samples,"medians_ms":medians,"decision_cpu_saved":saved,
              "passed":saved["total"]>=.35 and saved["after_win"]>=.7 and saved["active"]>=-.05}
    out.write_text(json.dumps(document,indent=2)+"\n")
    print(json.dumps(saved),flush=True)
    return document

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    commands=cli.add_subparsers(dest="mode",required=True)
    both=commands.add_parser("measure")
    one=commands.add_parser("sample")
    for sub in (both,one): sub.add_argument("host",choices=("mac","ubuntu"))
    one.add_argument("role",choices=("selected","trial"))
    for p in ("source","kit","game"): one.add_argument(p,type=lambda v:Path(v).resolve())
    one.add_argument("--count",action="store_true")
    for p in ("selected","trial","kit","game","out"): both.add_argument(p,type=lambda v:Path(v).resolve())
    args=vars(cli.parse_args())
    if args.pop("mode")=="sample": print(json.dumps(sample(**args)))
    else: measure(**args)
