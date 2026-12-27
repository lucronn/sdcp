"""Revisit the identified refill on the original organizer clock and seed."""
from pathlib import Path
from runpy import run_path
import json
import subprocess
import sys

from race import BENCH
from score import assess,first_difference


def run(root,previous,source,kit,book):
    root.mkdir()
    game=root/"trial"
    day,salt="2033-09-14","public-race-equal-rows-v1"
    recorder=BENCH/"unfamiliar-paddle/play.py"
    with (root/"game.log").open("x") as log:
        subprocess.run([sys.executable,"-B",recorder,source,kit,book,game,"off_line","--minutes",".5",
                        "--day",day,"--seed-salt",salt,"--published","--reuse-camera",previous/"pictures"],
                       stdout=log,stderr=subprocess.STDOUT,check=True)
    result={}
    views={}
    for role,folder in (("selected",previous),("trial",game)):
        report,pictures,keys,stripe=assess(folder,kit,source,day=day,salt=salt)
        result[role]=report
        views[role]=(pictures,keys,stripe)
    old,new=views["selected"],views["trial"]
    assert result["selected"]["opening"]==result["trial"]["opening"]
    result["first_action"]=first_difference(old[1],new[1])
    result["first_picture"]=first_difference(old[0],new[0])
    result["return_after_356"]={role:next((f for f in sorted(view[2]) if f>=356 and view[2][f]=="green"),None)
                                for role,view in views.items()}
    result["same_picture_at_356"]=old[0].get(356)==new[0].get(356)
    result["actions_at_356"]={role:view[1].get(356) for role,view in views.items()}
    replay=root/"replay"
    subprocess.run([sys.executable,"-B",BENCH/"unfamiliar-paddle/camera_replay.py",game,book,replay,
                    "--official",kit,"--practice-source",source],check=True,stdout=sys.stderr)
    checked=json.loads((replay/"comparison.json").read_bytes())
    assert checked["status"]=="matched"
    result["reproduced_trial_decisions"]=checked["matching_controls"]
    return result


if __name__=="__main__":
    print(json.dumps(run(*(Path(p).resolve() for p in sys.argv[1:])),indent=2))
