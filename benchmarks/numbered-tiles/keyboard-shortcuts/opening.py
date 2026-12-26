"""Time the selected puzzle reader on one original camera in a fresh Python process."""
from argparse import ArgumentParser
from collections import Counter
from functools import wraps
from hashlib import sha256
from pathlib import Path
from statistics import median
from time import process_time_ns
from types import SimpleNamespace
import json
import subprocess
import sys


def sample(game, source, kit, prepare_distance=False):
    sys.path[:0]=[str(source),str(kit)]
    import agent
    camera=json.loads((game/"pictures.json").read_bytes())[0]
    with (game/"turns.jsonl").open() as recorded:
        turn=json.loads(recorded.readline())
    data=(game/"pictures"/(camera["image"]+".jpg")).read_bytes()
    if sha256(data).hexdigest()!=turn["image_sha256"] or turn["frame"]!=camera["frame"]:
        raise ValueError("The opening camera and turn differ")
    agent.Agent()
    start=process_time_ns()
    if prepare_distance:
        agent.slide_walking_distances(4)
    preparation_ms=round((process_time_ns()-start)/1e6,3)
    obs=SimpleNamespace(info=camera["info"],frame=camera["frame"],last_action=turn["previous"])
    player=agent.OrderedPuzzle(keyboard=True)
    durations=Counter()
    def measured(name,fn):
        @wraps(fn)
        def capture(*args,**kwargs):
            start=process_time_ns()
            try:return fn(*args,**kwargs)
            finally:durations[name]+=process_time_ns()-start
        return capture
    for name in ("ordered_route","slide_walking_distances","ordered_grids","ordered_board"):
        setattr(agent,name,measured(name,getattr(agent,name)))
    start=process_time_ns()
    action=player.decide(agent.game_thumbnail(data,min(1024,obs.info["width"])),obs)
    durations["combined"]=process_time_ns()-start
    if action!=(turn["tool"],turn["params"]):
        raise ValueError("The opening action did not reproduce")
    return {"picture":camera["image"],"first_action":action,"preparation_ms":preparation_ms,
            "cpu_ms":{k:round(v/1e6,3) for k,v in durations.items()}}


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("game","source","kit"):
        cli.add_argument(name,type=lambda p:Path(p).resolve())
    cli.add_argument("--sample",action="store_true")
    cli.add_argument("--prepare-distance",action="store_true")
    cli.add_argument("--output",type=Path)
    args=cli.parse_args()
    if args.sample:
        print(json.dumps(sample(args.game,args.source,args.kit,args.prepare_distance)))
    else:
        if not args.output: cli.error("Provide --output for the five fresh measurements.")
        command=[sys.executable,__file__,args.game,args.source,args.kit,"--sample"]
        if args.prepare_distance:
            command.append("--prepare-distance")
        records=[json.loads(subprocess.check_output(command)) for _ in range(5)]
        assert all((r["picture"],r["first_action"])==(records[0]["picture"],records[0]["first_action"]) for r in records)
        medians={k:median(r["cpu_ms"][k] for r in records) for k in records[0]["cpu_ms"]}
        args.output.write_text(json.dumps({"samples":records,"median_cpu_ms":medians,
            "preparation_ms":median(r["preparation_ms"] for r in records),"prepared_distance":args.prepare_distance,
            "clock":"process CPU; component times are inclusive"},indent=2)+"\n")
        print(medians)
