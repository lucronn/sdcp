"""Time the effect of the remaining clock on the same frozen driver state and camera."""
from argparse import ArgumentParser
from copy import deepcopy
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import platform
from statistics import median
import sys
from time import process_time_ns
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent


def measure(game,source,kit,repeats):
    sys.path[:0]=[str(source),str(kit),str(HERE.parent/"visible-cap")]
    import agent
    from race_packets import CATALOG,restore
    pins=json.loads((HERE/"builds.json").read_bytes())["trial"]
    assert sha256((source/"agent.py").read_bytes()).hexdigest()==pins["agent"]
    receipt=json.loads((game/"practice.json").read_bytes())
    assert receipt["notebook_sha256"]==pins["notebook"]

    @lru_cache(maxsize=48)
    def jpeg(key):
        raw=(game/"pictures"/(key+".jpg")).read_bytes()
        assert sha256(raw).hexdigest()==key
        return raw

    driver=agent.Agent()
    catalog=None
    samples=[]
    with (game/"packets.jsonl").open() as camera,(game/"turns.jsonl").open() as turns:
        for record,line in zip(camera,turns,strict=True):
            packet,turn=json.loads(record),json.loads(line)
            catalog=packet.get(CATALOG,catalog)
            obs=restore(packet,catalog,jpeg)
            actual=SimpleNamespace(**obs)
            frame=actual.frame
            assert frame==turn["frame"] and packet["image"]==turn["image_sha256"]
            short=agent.racing_horizon(actual.info)
            expected=[turn["tool"],turn["params"]]
            if short<agent.TRACK_PLAN_TICKS or frame==200:
                distant=SimpleNamespace(**{**obs,"info":{**actual.info,"remaining_s":None}})
                cpu={"bounded":[],"unbounded":[]}
                replies={}
                for i in range(repeats):
                    order=("bounded","unbounded") if i%2==0 else ("unbounded","bounded")
                    for role in order:
                        player=deepcopy(driver)
                        use=actual if role=="bounded" else distant
                        start=process_time_ns()
                        answer=player.step(use,catalog)
                        cpu[role].append(process_time_ns()-start)
                        action=[answer.tool,answer.params]
                        if role=="bounded":assert action==expected
                        assert action==replies.setdefault(role,action)
                samples.append(dict(frame=frame,remaining_s=actual.info["remaining_s"],image=packet["image"],planned_frames=short,
                                    replies=replies,cpu_ns=cpu,median_ms={k:round(median(v)/1e6,3) for k,v in cpu.items()}))
            replay=driver.step(actual,catalog)
            assert [replay.tool,replay.params]==expected
    near=[s for s in samples if s["planned_frames"]<agent.TRACK_PLAN_TICKS]
    totals={name:round(sum(median(s["cpu_ns"][name]) for s in near)/1e6,3) for name in ("bounded","unbounded")}
    return dict(processor=platform.machine(),system=platform.system(),python=platform.python_version(),repeats=repeats,
                near_requests=len(near),sum_of_near_request_medians_ms=totals,samples=samples)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for arg in ("game","source","kit","output"):cli.add_argument(arg,type=lambda path:Path(path).resolve())
    cli.add_argument("--repeats",type=int,default=20)
    a=cli.parse_args()
    if a.repeats<2 or a.repeats%2:cli.error("Use a positive even number of repeats for balanced order")
    result=measure(a.game,a.source,a.kit,a.repeats)
    a.output.write_text(json.dumps(result,indent=2)+"\n")
    print(result["near_requests"],result["sum_of_near_request_medians_ms"])
