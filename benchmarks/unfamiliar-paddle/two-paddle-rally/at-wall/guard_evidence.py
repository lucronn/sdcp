"""Read the very same archived paddles through both versions of the camera reader."""
import json
from pathlib import Path
from statistics import median
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from audit import observations


def read_player(source, kit, folder):
    sys.path[:0]=[str(source),str(kit),str(HERE.parents[1])]
    from agent import Agent
    from paddle import RallyPlayer
    from camera_replay import camera_turns
    from kaggle_evaluation.core.relay import Client
    from gga.protocol import Observation

    player=Agent()
    evidence=[]
    for action,_,fields,tools,_ in camera_turns(folder,299,Client("localhost").serialize_request):
        row=dict(frame=action["frame"])
        def observer(frame,event,arg):
            if frame.f_code is not RallyPlayer.decide.__code__:
                return None
            if event=="return":
                v=frame.f_locals
                guards,prior=v.get("guards"),v.get("old_guards")
                if guards and prior and v["gray"].size==v["old_gray"].size and all(abs(a.y-b.y)<=2 for a,b in zip(guards,prior)):
                    width,height=fields["info"]["width"],fields["info"]["height"]
                    independent=observations(fields["image"],(width,height))
                    reads=[]
                    for side,guard in zip(("left","right"),guards):
                        lo,hi=independent[side][0]
                        y=(lo+hi)/2+(height-600)//2
                        estimated=(guard.x+.5)*height/v["gray"].width-.5
                        reads.append(round(abs(estimated-y),2))
                    row["center_errors_px"]=reads
            return observer
        sys.settrace(observer)
        try:
            reply=player.step(Observation(**fields),tools)
        finally:
            sys.settrace(None)
        row["same_action"]=(reply.tool,reply.params)==(action["tool"],action["params"])
        evidence.append(row)
    errors=[e for row in evidence for e in row.get("center_errors_px",[])]
    return dict(turns=len(evidence),eligible=len(errors)//2,matching_actions=sum(r["same_action"] for r in evidence),
                median_center_error_px=median(errors),maximum_error_px=max(errors),rows=evidence)


if __name__=="__main__":
    if sys.argv[1]=="one":
        print(json.dumps(read_player(*(Path(v) for v in sys.argv[2:]))))
    else:
        first,trial,kit,root,dest=map(Path,sys.argv[1:])
        result={}
        for layout in ("standard","wide"):
            result[layout]={}
            for role,source in (("previous",first),("trial",trial)):
                r=json.loads(subprocess.check_output([sys.executable,__file__,"one",source,kit,root/(layout+"-trial")]))
                if role=="previous":
                    assert r["matching_actions"]==r["turns"]
                result[layout][role]=r
        dest.write_text(json.dumps(result,indent=2)+"\n")
