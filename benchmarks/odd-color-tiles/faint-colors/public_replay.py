"""Compare notebooks on archived requests, defaulting to the four public games."""
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys

from faint_courses import BASE,COLOR,HERE
GAMES={"off_line","blarglike","cavebots","asteroid_capitalist"}


def compare(recording,selected,trial,kit,source,output,*,packages=(BASE,HERE),games=GAMES):
    sys.path[:0]=[str(kit),str(source)]
    from kaggle_evaluation.gga_gateway import _parse_action
    driver=run_path(str(COLOR.parent/"unfamiliar-paddle/camera_replay.py"))
    for book,folder in zip((selected,trial),packages,strict=True):
        assert sha256(book.read_bytes()).hexdigest()==json.loads((folder/"package.json").read_bytes())["notebook"]
    episodes=[r for r in driver["episodes"](recording) if r[0] in games]
    assert games and {r[0] for r in episodes}==set(games)
    output.mkdir()
    summary={"games":{},"first_difference":None}
    with (driver["participant"](source,kit,selected,output/"selected") as (first,old),
          driver["participant"](source,kit,trial,output/"trial") as (second,new),
          (output/"controls.jsonl").open("x") as out):
        summary.update(selected=old,revised=new)
        for game,folder,steps in episodes:
            matched=0
            seen=0
            for turn,ctx,obs,tools,request in driver["camera_turns"](folder,steps,first.serialize_request):
                controls=[]
                for client in (first,second):
                    reply=client.send("predict",request)
                    if not isinstance(reply,dict) or not isinstance(reply.get("tool"),str) or (reply.get("meta") or {}).get("error"):
                        raise RuntimeError(f"Missing participant reply at {game} frame {turn['frame']}")
                    controls.append(list(_parse_action(reply)))
                record={"game":game,"frame":turn["frame"],"request":ctx["wire_sha256"],"selected":controls[0],"revised":controls[1]}
                out.write(json.dumps(record,separators=(",",":"))+"\n")
                seen+=1
                matched+=controls[0]==controls[1]
                if controls[0]!=controls[1] and summary["first_difference"] is None:
                    summary["first_difference"]=record
            assert seen==steps
            summary["games"][game]={"verified_requests":seen,"matching_controls":matched}
    summary["controls_sha256"]=sha256((output/"controls.jsonl").read_bytes()).hexdigest()
    return summary


if __name__=="__main__":
    print(json.dumps(compare(*(Path(p).resolve() for p in sys.argv[1:])),indent=2))
