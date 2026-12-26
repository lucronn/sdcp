"""Supplement the first Linux result by alternating the same 16-picture blocks on one logical CPU."""
import argparse
from collections import Counter
import ctypes
from functools import lru_cache
from hashlib import sha256
import json
from multiprocessing import get_context
import os
from pathlib import Path
from time import process_time_ns
from types import SimpleNamespace
import sys
import traceback

from benchmark import HERE, read, save
from run import ORGANIZER, ROLES, restore


def driver(connection, root, role, core):
    try:
        os.sched_setaffinity(0,{core})
        current_cpu=ctypes.CDLL(None).sched_getcpu
        current_cpu.argtypes=[];current_cpu.restype=ctypes.c_int
        sys.path[:0]=[str(root/role),str(root/"kit"),str(HERE.parent/"visible-cap")]
        import agent
        from race_packets import CATALOG, restore as unpack
        assert sha256(Path(agent.__file__).read_bytes()).hexdigest()==read(HERE/"builds.json")[role]["agent"]
        game=root/"cameras/stock-release"
        player=agent.Agent()
        @lru_cache(maxsize=64)
        def jpeg(key):
            data=(game/"pictures"/(key+".jpg")).read_bytes()
            assert sha256(data).hexdigest()==key
            return data
        prior_ns=0;prior_calls=0
        original=agent.previous_road_marks
        def observed(*args):
            nonlocal prior_ns,prior_calls
            begin=process_time_ns();value=original(*args);prior_ns+=process_time_ns()-begin
            prior_calls+=1
            return value
        agent.previous_road_marks=observed
        connection.send({"ready":True,"affinity":sorted(os.sched_getaffinity(0))})
        with (game/"packets.jsonl").open() as pictures,(game/"turns.jsonl").open() as turns:
            stream=zip(pictures,turns,strict=True);catalog=None
            for command in iter(connection.recv,None):
                count=command;elapsed=0;cpu=Counter();prior_ns=0;prior_calls=0;first=None
                for i in range(count):
                    raw,truth=next(stream);packet,expected=json.loads(raw),json.loads(truth)
                    catalog=packet.get(CATALOG,catalog)
                    obs=SimpleNamespace(**unpack(packet,catalog,jpeg))
                    if first is None:first=obs.frame
                    cpu[current_cpu()]+=1
                    begin=process_time_ns();choice=player.step(obs,catalog);elapsed+=process_time_ns()-begin
                    cpu[current_cpu()]+=1
                    if (choice.tool,choice.params)!=(expected["tool"],expected["params"]):
                        raise ValueError(f"{role} changed the game move at {obs.frame}")
                connection.send(dict(first=first,last=obs.frame,calls=count,step_ns=elapsed,history_ns=prior_ns,
                                     history_calls=prior_calls,cpu=dict(cpu)))
            assert next(stream,None) is None
    except BaseException:
        connection.send({"error":traceback.format_exc()})
        raise
    finally:connection.close()


def block_pair(root,core,offset):
    context=get_context("spawn");steps=read(root/"cameras/stock-release/practice.json")["steps"]
    peers={};workers=[]
    def receive(port):
        if not port.poll(120):raise RuntimeError("Linux timing worker has not answered for two minutes")
        msg=port.recv()
        if "error" in msg:raise RuntimeError(msg["error"])
        return msg
    try:
        for role in ROLES:
            parent,child=context.Pipe()
            worker=context.Process(target=driver,args=(child,root,role,core));worker.start()
            child.close();peers[role]=parent;workers.append(worker)
            assert receive(parent)=={"ready":True,"affinity":[core]}
        blocks=[]
        for start in range(0,steps,16):
            order=ROLES if (start//16+offset)%2==0 else tuple(reversed(ROLES))
            block={"order":order}
            for role in order:
                conn=peers[role];conn.send(min(16,steps-start));block[role]=receive(conn)
                assert list(block[role]["cpu"])==[core]
            assert block["release"]["first"]==block["trial"]["first"] and block["release"]["last"]==block["trial"]["last"]
            blocks.append(block)
        for conn in peers.values():conn.send(None)
        for worker in workers:
            worker.join(10)
            if worker.exitcode!=0:raise RuntimeError(f"Timing worker exited {worker.exitcode}")
    finally:
        for worker in workers:
            if worker.is_alive():worker.terminate();worker.join()
        for conn in peers.values():conn.close()
    readings={role:{key:sum(b[role][key] for b in blocks) for key in ("calls","step_ns","history_ns","history_calls")} for role in ROLES}
    assert all(r["calls"]==steps and r["history_calls"]==2853 for r in readings.values())
    return dict(core=core,initial_order=blocks[0]["order"],totals=readings,blocks=blocks)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("root",type=lambda t:Path(t).resolve())
    a=p.parse_args();root=a.root
    ORGANIZER["stage"](root,None,study=HERE,test_pattern="test_race_history_components.py")
    restore(root,root/"archives");evidence=root/"evidence";evidence.mkdir(exist_ok=True)
    allowed=sorted(os.sched_getaffinity(0));runs=[]
    for core in allowed[:2]:
        for offset in (0,1):
            run=block_pair(root,core,offset)
            save(evidence/f"cpu-{core}-order-{offset}.json",run)
            runs.append({k:v for k,v in run.items() if k!="blocks"})
            print(core,offset,run["totals"],flush=True)
    save(evidence/"paired-cpu.json",dict(allowed=allowed,blocks_of=16,first_cores=allowed[:2],runs=runs))

if __name__=="__main__":main()
