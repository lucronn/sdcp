"""Time fresh frozen runtimes on a complete, ordered sequence of original maze requests."""
import argparse
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
import time
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent


def digest(values):
    return sha256(json.dumps(values,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def run_one(role, mode, runtime, official, capture, identity_path=HERE/"identity.json"):
    ids = json.loads(identity_path.read_bytes())
    assert sha256((runtime/"agent.py").read_bytes()).hexdigest() == ids[role+"_agent"]
    sys.path[:0] = [str(runtime),str(official)]
    import agent
    rows = [json.loads(l) for l in (capture/"navigator.jsonl").read_text().splitlines()]
    calls = [c for row in rows for c in row["rescue"]]
    if mode == "rescue":
        requests = [(list(c["cells"]),c["player"],c["stairs"],c["charge"],dict(c["headings"]),c["options"]) for c in calls]
        expected = [c["result"] for c in calls]
        def work():
            return [agent.rescue_flower(c,p,s,q,h,**kw) for c,p,s,q,h,kw in requests]
    else:
        pictures = {}
        requests = []
        for row in rows:
            key = row["image"]
            if key not in pictures:
                data = (capture/"pictures"/(key+".jpg")).read_bytes()
                assert sha256(data).hexdigest() == key
                pictures[key] = data
            request = SimpleNamespace(frame=row["frame"],elapsed_s=row["elapsed_s"],info=row["info"],
                                      image=pictures[key],last_action=row["last_action"])
            requests.append((request,row["require_match"]))
        nav = agent.DungeonNavigator()
        expected = [row["returned"] for row in rows]
        def work():
            return [nav.step(obs,require_match=match) for obs,match in requests]
    assert agent.flower_intercept_board.cache_info().currsize == 0
    start_wall = time.perf_counter_ns()
    start_cpu = time.process_time_ns()
    result = work()
    elapsed_cpu = time.process_time_ns()-start_cpu
    elapsed = time.perf_counter_ns()-start_wall
    if mode == "navigator":
        result = [asdict(a) if a is not None else None for a in result]
    assert result == expected, next((i for i,(a,b) in enumerate(zip(result,expected)) if a!=b),None)
    return dict(calls=len(result),sha256=digest(result),cpu_ns=elapsed_cpu,elapsed_ns=elapsed)


def paired(host, parent, candidate, official, capture):
    pairs = []
    for index in range(-1,7):
        order = ["candidate","parent"] if index%2==0 else ["parent","candidate"]
        output = {}
        for role in order:
            runtime = parent if role == "parent" else candidate
            output[role] = {}
            for mode in ("rescue","navigator"):
                cmd = [sys.executable,str(HERE/"bench.py"),"one",role,mode,str(runtime),str(official),str(capture)]
                output[role][mode] = json.loads(subprocess.check_output(cmd))
        if index >= 0:
            pairs.append(dict(order=order,timings=output))
    def change(mode,field):
        ratios=[p["timings"]["candidate"][mode][field]/p["timings"]["parent"][mode][field] for p in pairs]
        return round(100*(median(ratios)-1),2)
    return dict(host=host,pairs=pairs,percent_change={mode:{field:change(mode,field) for field in ("cpu_ns","elapsed_ns")}
                                                     for mode in ("rescue","navigator")})


if __name__=="__main__":
    if sys.argv[1]=="one":
        print(json.dumps(run_one(sys.argv[2],sys.argv[3],*map(Path,sys.argv[4:]))))
    else:
        parser=argparse.ArgumentParser(description=__doc__)
        parser.add_argument("host",choices=("mac","linux"))
        for name in ("parent","candidate","official","capture"):
            parser.add_argument(name,type=Path)
        args=parser.parse_args()
        print(json.dumps(paired(args.host,args.parent,args.candidate,args.official,args.capture),indent=2))
