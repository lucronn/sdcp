"""Check each correction against the original key receipt and independently pictured movement."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import sys
from unittest.mock import patch

from PIL import Image, ImageStat
from match import HERE, PADDLE, PINS

SENSOR = run_path(str(HERE.parents[1]/"audit.py"))


def read(path):
    return json.loads(path.read_bytes())


def capture(folder):
    times = {}
    packets = {}
    for p in read(folder/"pictures.json"):
        packets[p["frame"]] = p
        for t,h in p["recent"]:
            tick = round(t*20)
            assert abs(tick-t*20) < .001 and times.setdefault(tick,h) == h
    moves = {r["frame"]:r for r in (json.loads(x) for x in (folder/"turns.jsonl").read_bytes().splitlines())}
    assert packets.keys() == moves.keys()
    return times,packets,moves


def raw(folder, key):
    data=(folder/"pictures"/(key+".jpg")).read_bytes()
    assert sha256(data).hexdigest()==key
    return data


def prove(folder, frame, key, side, direction, timeline, packets, moves):
    issued,ack = frame-8,frame-4
    before = moves[issued]
    assert before["tool"]=="hold_keys" and before["params"]["keys"]==[key]
    receipt=moves[ack]["previous"]
    assert receipt["tool"]=="hold_keys" and receipt["ok"] and receipt["frame"]==ack
    assert not receipt.get("dropped") and not receipt.get("replaced") and packets[ack]["held"]["keys"]==[key]
    readings=[]
    for n in range(ack,frame+1):
        h=timeline[n]
        positions=SENSOR["observations"](raw(folder,h),(960,680),dark_ink=True)
        centers=[sum(positions[s][0])/2 for s in ("left","right")]
        readings.append(dict(frame=n,jpeg=h,centers=centers))
    expected,other=side,1-side
    same=[r["centers"][expected] for r in readings]
    travel=[r["centers"][other] for r in readings]
    assert max(same)-min(same)<=2 and direction*(travel[-1]-travel[0])>=3
    assert all(direction*(b-a)>=-2 for a,b in zip(travel,travel[1:]))
    return dict(issued=issued,acknowledged=ack,confirmed=frame,key=key,expected_side=("left","right")[side],
                moving_side=("left","right")[other],direction="down" if direction>0 else "up",pictures=readings)


def decisions(source,kit,folder,steps):
    sys.path[:0]=[str(source),str(kit),str(PADDLE)]
    from agent import Agent
    from camera_replay import camera_turns
    from gga.protocol import Observation
    from kaggle_evaluation.core.relay import Client
    from paddle import PaddleMotion

    timeline,packets,moves=capture(folder)
    confirmed={}
    corrections=[]
    original=PaddleMotion.update
    def measured(self,obs,size,middle,end,pulse,bindings):
        window=self.window
        previous=self.contrary
        changed=original(self,obs,size,middle,end,pulse,bindings)
        if window and (changed or self.contrary and self.contrary[1]==obs.frame):
            side,key,direction,_=window
            confirmed[obs.frame]=(key,side,direction)
        if changed:
            assert previous and window and key!=previous[0]
            proof=[prove(folder,frame,*confirmed[frame],timeline,packets,moves) for frame in (previous[1],obs.frame)]
            corrections.append(dict(frame=obs.frame,seconds=obs.elapsed_s,prior_bindings=dict(bindings),evidence=proof))
        return changed
    agent=Agent()
    count=0
    with patch.object(PaddleMotion,"update",measured):
        for turn,_,fields,tools,_ in camera_turns(folder,steps,Client("localhost").serialize_request):
            response=agent.step(Observation(**fields),tools)
            assert (response.tool,response.params)==(turn["tool"],turn["params"]), turn["frame"]
            count+=1
    assert count==steps
    return dict(matching_replayed_controls=count,corrections=corrections)


def marker(folder, timeline):
    prior=False
    for n,key in sorted(timeline.items()):
        with Image.open(BytesIO(raw(folder,key))) as photo:
            r,g,b=ImageStat.Stat(photo.convert("RGB").crop((8,8,16,16))).median
        on=(r>g+75 and b>g+40)
        assert on or g>r+60
        if on:
            assert prior
            return n
        prior=True
    raise ValueError("The camera never pictured the control handoff")


def summarize(root,case,source,kit,pins=PINS):
    scores={}
    traces={}
    for role in ("selected","trial"):
        folder=root/(case+"-"+role)
        score=SENSOR["score"](folder,pins[role],dark_ink=True)
        scores[role]=score
        traces[role]=capture(folder)
        if case in ("handoff","late"):
            score["switch_frame"]=marker(folder,traces[role][0])
        late=[e for e in score["events"] if e["t"]>=30]
        best=length=0
        prior=None
        for event in late:
            if event["kind"]=="pass":
                length,prior=0,None
            else:
                length=length+1 if event["side"]!=prior else 1
                prior=event["side"]
                best=max(best,length)
        score["late_returns"]=sum(e["kind"]=="return" for e in late)
        score["late_longest"]=best
    a,b=scores.values()
    assert a["opening"]==b["opening"] and a["seed"]==b["seed"]
    common=set(traces["selected"][0]) & set(traces["trial"][0])
    matched_pics=sum(traces["selected"][0][k]==traces["trial"][0][k] for k in common)
    def requests(role):
        return {k:(v["tool"],v["params"]) for k,v in traces[role][2].items()}
    baseline,trial=requests("selected"),requests("trial")
    matched=sum(baseline[k]==trial[k] for k in baseline.keys() & trial.keys())
    replay=decisions(source,kit,root/(case+"-trial"),b["replies"])
    flips=replay["corrections"]
    if case=="correct":
        passes=(not flips and matched==299 and matched_pics==1196)
    elif case=="exchanged":
        passes=bool(flips and b["longest"]>=4 and b["returns"]>a["returns"] and b["passes"]<a["passes"])
    else:
        passes=(bool(flips) and all(f["frame"]>b["switch_frame"] for f in flips)
                and b["late_longest"]>=3 and b["late_returns"]>a["late_returns"])
    return dict(**scores,matching_pictures=matched_pics,matching_controls=matched,**replay,
                passed=bool(a["complete"] and b["complete"] and passes))


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for name in ("root","source","official_kit","output"):
        p.add_argument(name,type=Path)
    p.add_argument("--case",choices=("correct","exchanged","handoff","late"),required=True)
    p.add_argument("--steady",action="store_true")
    args=p.parse_args()
    pins=read(HERE/"steady/pins.json") if args.steady else PINS
    result=summarize(args.root,args.case,args.source,args.official_kit,pins)
    args.output.write_text(json.dumps(result,indent=2)+"\n")
    print({role: (s["longest"],s["passes"],s["replies"]) for role,s in result.items() if role in ("selected","trial")},
          "corrections",[e["frame"] for e in result["corrections"]],"passed",result["passed"])
