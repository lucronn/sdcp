"""Switch only the earlier-picture reader between two stateful players inside one Linux process."""
import argparse
import ast
from collections import Counter
from copy import deepcopy
import ctypes
from functools import lru_cache
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from time import process_time_ns
from types import SimpleNamespace

from benchmark import HERE,read,save
from run import ORGANIZER,ROLES,restore


def saved_reader(root,agent):
    baseline=(root/"release/agent.py").read_bytes()
    assert sha256(baseline).hexdigest()==read(HERE/"builds.json")["release"]["agent"]
    wanted={"road_marks","previous_road_marks"}
    tree=ast.parse(baseline)
    functions=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name in wanted]
    assert {fn.name for fn in functions}==wanted
    globals_=dict(vars(agent))
    exec(compile(ast.Module(body=functions,type_ignores=[]),"<pinned selected road reader>","exec"),globals_)
    return globals_["previous_road_marks"]


def sweep(root,core,offset):
    os.sched_setaffinity(0,{core})
    current_cpu=ctypes.CDLL(None).sched_getcpu;current_cpu.argtypes=[];current_cpu.restype=ctypes.c_int
    sys.path[:0]=[str(root/"trial"),str(root/"kit"),str(HERE.parent/"visible-cap")]
    import agent
    from race_packets import CATALOG,restore as unpack
    assert sha256(Path(agent.__file__).read_bytes()).hexdigest()==read(HERE/"builds.json")["trial"]["agent"]
    game=root/"cameras/stock-release"
    players={role:agent.Agent() for role in ROLES}
    readers={"release":saved_reader(root,agent),"trial":agent.previous_road_marks}
    @lru_cache(maxsize=64)
    def jpeg(key):
        data=(game/"pictures"/(key+".jpg")).read_bytes();assert sha256(data).hexdigest()==key
        return data
    totals={role:Counter() for role in ROLES};record=[];matches=0;catalog=None
    @lru_cache(maxsize=2)
    def measured_reader(role):
        def measured(*args):
            start=process_time_ns();result=readers[role](*args);ns=process_time_ns()-start
            per_turn[role]["reads"]+=1;per_turn[role]["reader_ns"]+=ns;geometry[role].append(result)
            return result
        return measured
    with (game/"packets.jsonl").open() as packets,(game/"turns.jsonl").open() as turns:
        for i,(line,reference) in enumerate(zip(packets,turns,strict=True)):
            packet,expected=json.loads(line),json.loads(reference);catalog=packet.get(CATALOG,catalog)
            fields=unpack(packet,catalog,jpeg)
            obs={role:SimpleNamespace(**deepcopy(fields)) for role in ROLES}
            first=(i+offset)%2
            per_turn={role:Counter() for role in ROLES};geometry={role:[] for role in ROLES}
            for role in (ROLES[first],ROLES[1-first]):
                agent.previous_road_marks=measured_reader(role)
                assert current_cpu()==core
                start=process_time_ns();out=players[role].step(obs[role],catalog);duration=process_time_ns()-start
                assert current_cpu()==core and (out.tool,out.params)==(expected["tool"],expected["params"])
                per_turn[role]["step_ns"]=duration
                totals[role].update(per_turn[role])
            if geometry["release"]!=geometry["trial"]:raise ValueError(f"Different boxes at frame {expected['frame']}")
            matches+=1;record.append([expected["frame"],ROLES[first],per_turn])
    assert matches==2999 and all(s["reads"]==2853 for s in totals.values())
    return dict(core=core,first=ROLES[offset],matches=matches,totals=totals,turns=record)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("root",type=lambda s:Path(s).resolve())
    p.add_argument("--one",nargs=2,type=int,metavar=("CPU","ORDER"));a=p.parse_args();root=a.root
    evidence=root/"evidence"
    if a.one:
        core,offset=a.one;row=sweep(root,core,offset);save(evidence/f"within-{core}-{offset}.json",row)
        print(core,offset,row["totals"],flush=True);return
    ORGANIZER["stage"](root,None,study=HERE,test_pattern="test_race_history_components.py")
    restore(root,root/"archives");evidence.mkdir(exist_ok=True)
    allowed=sorted(os.sched_getaffinity(0));runs=[]
    for core in allowed[:2]:
        for offset in (0,1):
            subprocess.run([sys.executable,__file__,root,"--one",str(core),str(offset)],check=True)
            row=read(evidence/f"within-{core}-{offset}.json")
            runs.append({k:v for k,v in row.items() if k!="turns"})
    save(evidence/"within-process.json",dict(allowed=allowed,runs=runs))

if __name__=="__main__":main()
