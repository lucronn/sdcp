"""Locate the first changed movement and measure both estimates against the shared next picture."""
from argparse import ArgumentParser
from hashlib import sha256
from math import dist
from pathlib import Path
import sys
import json
from types import SimpleNamespace
from flight_pair import read


def measure(live,pair,trial,kit):
    sys.path[:0]=[str(trial),str(kit)]
    from agent import confirmed_flight_keys, game_frame, player_ship, shield_approach_drift, white_pixels, flight_shields
    f=pair["first_changed_request"]
    if not pair["comparable"] or f is None or (pair["first_changed_picture"] is not None and pair["first_changed_picture"]<=f+4):
        raise ValueError("The recorded paths do not share the next decision picture")
    case=pair["case"]
    folder=live/(case+"-selected")
    cameras={r:{v["frame"]:v for v in read(live/(case+"-"+r)/"pictures.json")} for r in ("selected","trial")}
    turns={v["frame"]:v for v in map(json.loads,(folder/"turns.jsonl").read_text().splitlines())}
    ships=[];shields=[];hashes=[]
    for frame in (f-4,f,f+4):
        key=cameras["selected"][frame]["image"]
        raw=(folder/"pictures"/(key+".jpg")).read_bytes()
        if sha256(raw).hexdigest()!=key or cameras["trial"][frame]["image"]!=key:
            raise ValueError("The two forecasts are not being scored against the same photos")
        board,_=game_frame(raw);r,g,b=board.split();white=white_pixels(r,g,b)
        hull=player_ship(r,g,b,white)
        if hull is None:
            raise ValueError("Hull unreadable in shared camera")
        ships.append(hull);shields.append(flight_shields(r,g,b,white));hashes.append(key)
    old,now,later=ships
    motion=tuple(b-a for a,b in zip(old,now))
    state=SimpleNamespace(frame=f,held=cameras["selected"][f]["held"],last_action=turns[f]["previous"])
    held=confirmed_flight_keys(state)
    shield=min(shields[0]&shields[1],key=lambda p:dist(p,now))
    if held is None or dist(shield,now)>24:
        raise ValueError("First changed turn has no eligible shield")
    drift=shield_approach_drift(now,shield,motion,held)
    baseline=tuple(a+b for a,b in zip(now,motion))
    estimate=tuple(a+b for a,b in zip(now,drift))
    return dict(frame=f,next_frame=f+4,seconds=f/20,previous=old,ship=now,observed=later,held=held,shield=shield,
                baseline=baseline,estimate=estimate,baseline_error_px=round(dist(baseline,later),3),
                trial_error_px=round(dist(estimate,later),3),original_jpegs=hashes)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for name in ("live","scorecard","trial_source","kit","output"):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    d=measure(a.live,read(a.scorecard),a.trial_source,a.kit)
    a.output.write_text(json.dumps(d,indent=2)+"\n");print(d)
