"""Isolate straight-run compression and click-cost search using checked live board states."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from measure import CASES,expected_line,read,save,HERE


def parent_route(agent, sdk, board):
    # Import each released agent in its own process so its normal local modules are used.
    script = ("import json,sys; sys.path[:0]=sys.argv[1:3]; from agent import ordered_route; "
              "b,side=json.load(sys.stdin); print(json.dumps(ordered_route(b,side)))")
    job = subprocess.run([sys.executable,"-c",script,str(agent),str(sdk)],
                         input=json.dumps([board,int(len(board)**.5)]),capture_output=True,text=True,check=True)
    return json.loads(job.stdout)


def compare(live, analysis, previous, trial, sdk, dest):
    data=read(analysis/"results.json")["games"]
    assert sha256((previous/"sdcp-contest.ipynb").read_bytes()).hexdigest()==read(HERE/"release.json")["notebook"]
    assert sha256((trial/"sdcp-contest.ipynb").read_bytes()).hexdigest()==read(HERE/"builds.json")["trial"]["notebook"]
    sys.path[:0]=[str(trial/"installed"),str(sdk)]
    from agent import plan_line_clicks
    result={}
    for case,(side,_,_) in CASES.items():
        board=data[case+"-previous"]["initial"]
        raw=parent_route(previous/"installed",sdk,board)
        pressed=[e["clicked"] for e in read(analysis/(case+"-previous.json"))]
        assert pressed==raw[:len(pressed)]
        state=board[:]
        compressed=[]
        previous_delta=None
        for end in raw:
            delta=end-state.index(0)
            after,count=expected_line(state,end,side)
            assert count==1
            if delta==previous_delta:
                compressed[-1]=end
            else:
                compressed.append(end)
            previous_delta=delta
            state=after
        goal=[*range(1,side**2),0]
        assert state==goal
        state=board[:]
        for end in compressed:
            state,_=expected_line(state,end,side)
        assert state==goal

        state=board[:]
        route=compressed
        clicks=[]
        changes=[]
        while route:
            improved=plan_line_clicks(tuple(state),side,route)
            if len(improved)<len(route):
                changes.append(dict(after_confirmed_clicks=len(clicks),previous=len(route),chosen=len(improved)))
            assert len(improved)<=len(route)
            end,*route=improved
            state,_=expected_line(state,end,side)
            clicks.append(end)
        assert state==goal
        new_moves=read(analysis/(case+"-trial.json"))
        assert [m["clicked"] for m in new_moves]==clicks[:len(new_moves)]
        row=dict(adjacent=len(raw),combined=len(compressed),planned=len(clicks),search_changes=changes,
                 full_previous_route_observed=len(pressed)==len(raw),
                 full_planned_route_observed=len(new_moves)==len(clicks),
                 first_multitile=next((m for m in new_moves if m["tiles"]>1),None))
        for role in ("previous","trial"):
            turns=[json.loads(l) for l in (live/(case+"-"+role)/"game/turns.jsonl").read_text().splitlines()]
            ms=[t["relay_ms"] for t in turns]
            row[role+"_reply_ms"]=dict(first=ms[0],median=sorted(ms)[len(ms)//2],maximum=max(ms))
        result[case]=row
    save(dest,result)
    print({k:(v["adjacent"],v["combined"],v["planned"]) for k,v in result.items()})

if __name__=="__main__":
    compare(*(Path(x).resolve() for x in sys.argv[1:]))
