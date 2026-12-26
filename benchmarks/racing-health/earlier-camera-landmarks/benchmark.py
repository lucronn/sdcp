"""Measure complete player decisions and separately audit every ordered landmark answer."""
import argparse
from contextlib import ExitStack
from functools import lru_cache
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
from time import process_time_ns
from types import SimpleNamespace
from unittest.mock import patch
import sys

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_bytes())


def save(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n")


def measure(game, source, kit, role, audit):
    sys.path[:0] = [str(source), str(kit), str(HERE.parent / "visible-cap")]
    from race_packets import CATALOG, restore
    import agent
    pins=read(HERE/"builds.json")
    assert sha256(Path(agent.__file__).read_bytes()).hexdigest()==pins[role]["agent"]
    practice=read(game/"practice.json")
    assert practice["notebook_sha256"]==pins["release"]["notebook"] and not practice["agent_errors"]
    times=[];landmarks=[];speeds=[]; eligible=0;fallback=0
    player=agent.Agent()
    frame=0
    @lru_cache(maxsize=64)
    def photo(key):
        raw=(game/"pictures"/(key+".jpg")).read_bytes()
        if sha256(raw).hexdigest()!=key:raise ValueError("Camera digest mismatch")
        return raw
    old=agent.previous_road_marks
    def watch(raw, size):
        boxes=old(raw,size)
        landmarks.append([frame,sha256(raw).hexdigest(),boxes])
        return boxes
    if role=="trial":
        fast=agent.earlier_road_components
        def count(raw):
            nonlocal eligible,fallback
            answer=fast(raw)
            if answer is None:fallback+=1
            else:eligible+=1
            return answer
    actions=sha256(); toolset=None
    with ExitStack() as stack:
        if audit:
            stack.enter_context(patch.object(agent,"previous_road_marks",watch))
            if role=="trial":stack.enter_context(patch.object(agent,"earlier_road_components",count))
        packets=stack.enter_context((game/"packets.jsonl").open())
        turns=stack.enter_context((game/"turns.jsonl").open())
        for line,ref in zip(packets,turns,strict=True):
            packet,ref=json.loads(line),json.loads(ref)
            toolset=packet.get(CATALOG,toolset)
            obs=SimpleNamespace(**restore(packet,toolset,photo))
            frame=obs.frame
            start=process_time_ns();answer=player.step(obs,toolset);times.append(process_time_ns()-start)
            if frame!=ref["frame"] or packet["image"]!=ref["image_sha256"] or (answer.tool,answer.params)!=(ref["tool"],ref["params"]):
                raise ValueError(f"Decision changed on frame {frame}")
            actions.update(json.dumps([frame,answer.tool,answer.params],sort_keys=True).encode()+b"\n")
            if audit:speeds.append([frame,player.race_scroll.speed])
    assert len(times)==practice["steps"]
    row=dict(turns=len(times),actions_sha256=actions.hexdigest(),cpu_ms=sum(times)/1e6,
             p95_ms=sorted(times)[ceil(.95*len(times))-1]/1e6)
    if audit:
        row.update(landmarks=landmarks,speeds=speeds,direct=eligible,fallback=fallback)
    return row


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("game","source","kit","out"):p.add_argument(n,type=lambda s:Path(s).resolve())
    p.add_argument("role",choices=("release","trial"))
    p.add_argument("--audit",action="store_true")
    args=p.parse_args()
    save(args.out,measure(args.game,args.source,args.kit,args.role,args.audit))
