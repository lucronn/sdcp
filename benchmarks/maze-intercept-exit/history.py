"""Replay the two frozen notebooks with the organizer pictures and actual paid actions."""
import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent


def evaluate(runtime, official, root, role):
    identity=json.loads((HERE/"identity.json").read_bytes())
    assert sha256((runtime/"agent.py").read_bytes()).hexdigest()==identity[role+"_agent"]
    sys.path[:0]=[str(runtime),str(official),str(root/"maze-retry-stairs")]
    import agent
    from replay import game, replay_turns

    prior=root/"maze-flower-approach"
    earlier=root/"maze-flower-response"
    dates={}
    for name,source,donors in (
        ("april",root/"maze-next-floor/april-control-repeat",[earlier/"april",root/"maze-flower-reserve/april"]),
        ("september",earlier/"september",[earlier/"september"])):
        rows=game(source)["turns"]
        dates[name]=dict(recorded=len(rows),result=replay_turns(agent.DungeonNavigator(),rows,donors))
    ordinary=game(prior/"mac-july")
    assert ordinary["served"]==ordinary["practice"]["notebook_sha256"]==identity["parent"]
    recorded=ordinary["turns"]
    donor=earlier/"july-control"
    old=game(donor)["turns"]
    identity_fields=lambda r:(r["frame"],r["image_sha256"],r["tool"],r["params"])
    fork=next(i for i,(a,b) in enumerate(zip(recorded,old)) if identity_fields(a)!=identity_fields(b))
    nav=agent.DungeonNavigator()
    prefix=replay_turns(nav,recorded[:fork],[donor])
    if prefix["matched"]!=fork:
        dates["july"]=dict(inherited=fork,result=prefix)
        return dict(role=role,notebook=identity[role],days=dates)
    with gzip.open(donor/"navigator.jsonl.gz") as stream:
        fields={r["frame"]:(r["info"],r["require_match"]) for r in map(json.loads,stream)}
    checked=0
    first=None
    for row in recorded[fork:]:
        frame,digest=row["frame"],row["image_sha256"]
        if frame>7400:
            break
        paths=[p/(digest+".jpg") for p in (HERE/"pictures",prior/"mac-july/pictures",prior/"pictures",root/"maze-flower-rescue/july/pictures")]
        if digest=="487de10dbded5d168be3f36841c786c756d628a7a84fe27ba4062aa9f6eb4b2a":
            paths.append(root/"maze-flower-rescue/floor-52/floor-50-turn.jpg")
        photo=next(p for p in paths if p.is_file()).read_bytes()
        assert sha256(photo).hexdigest()==digest
        info,request=fields[frame]
        assert not request and set(info)=={"width","height","fps","grid_frames","remaining_s"}
        assert (info["width"],info["height"],info["fps"],info["grid_frames"])==(1600,1000,row["fps"],row["grid_frames"])
        assert abs(info["remaining_s"]-(600-row["seconds"]))<1e-6
        obs=SimpleNamespace(image=photo,info=info,frame=frame,elapsed_s=row["seconds"],last_action=row["previous"] or {})
        reply=nav.step(obs,require_match=request)
        checked+=1
        if (reply.tool,reply.params)!=(row["tool"],row["params"]):
            first=dict(frame=frame,picture=digest,old=[row["tool"],row["params"]],new=[reply.tool,reply.params])
            break
    dates["july"]=dict(inherited=fork,original_pictures=checked,matched=fork+checked-int(first is not None),
                       first_changed=first,last_verified_frame=frame if first else 7400)
    return dict(role=role,notebook=identity[role],days=dates)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    for arg in ("runtime","official","benchmarks"):
        parser.add_argument(arg,type=Path)
    parser.add_argument("role",choices=("parent","candidate"))
    args=parser.parse_args()
    print(json.dumps(evaluate(args.runtime,args.official,args.benchmarks,args.role),indent=2))
