"""Compare the actual July practices, with original pictures for each reported fork outcome."""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"maze-next-floor"))
from compare import action, read_game
from verify import accepted, read_picture


def picture(row, files):
    path = files/(row["image_sha256"] + ".jpg")
    assert sha256(path.read_bytes()).hexdigest() == row["image_sha256"]
    tiles, hud = read_picture(path)
    assert hud == row["hud"]
    player = tiles.index("@") if tiles.count("@")==1 else None
    seen = row.get("maze_tiles")
    if player is not None:
        assert seen and seen[player]=="@"
    return dict(frame=row["frame"], picture=row["image_sha256"], cell=player, hud=hud,
                exact_board=tiles==seen)


def opening_agreement(parent, trial):
    a={r["frame"]:r for r in parent}
    b={r["frame"]:r for r in trial}
    matched=0
    for frame in range(4, max(b)+1,4):
        old,new=a.get(frame),b.get(frame)
        if old is None or new is None:
            return matched,dict(frame=frame,parent_received=old is not None,trial_received=new is not None)
        if (old["image_sha256"],action(old)) != (new["image_sha256"],action(new)):
            return matched,dict(frame=frame,same_picture=old["image_sha256"]==new["image_sha256"],
                                old=action(old),new=action(new))
        matched+=1
    return matched,None


def follow(turns, target, files):
    reference=target["maze_tiles"]
    event=[]
    for i,row in enumerate(turns):
        if row.get("maze_tiles")!=reference or row.get("hud")!=target["hud"] or row["tool"]!="press_key":
            continue
        found=dict(start=picture(row,files),identical_picture=row["image_sha256"]==target["image_sha256"],
                   action=action(row),acknowledged=False,arrival=None,award=None,next_floor=None)
        if i+1<len(turns):
            found["acknowledged"]=accepted(turns[i+1],row)
        start=found["start"]
        played_floor=start["hud"]["floor"]
        for j in range(i+1,len(turns)):
            later=turns[j]
            hud=later.get("hud")
            board=later.get("maze_tiles")
            if not hud:continue
            if hud["floor"]<played_floor or hud["battery"]==0:break
            if not board or board.count("@")!=1 or board.count(">")!=1:continue
            if hud["floor"]>played_floor:
                found["next_floor"]=picture(later,files)
                break
            if found["arrival"] is None and board.index("@")!=start["cell"]:
                found["arrival"]=dict(**picture(later,files),action=action(later))
            if found["award"] is None and hud["nutrients"]>start["hud"]["nutrients"]:
                found["award"]=picture(later,files)
        event.append(found)
    return event


def analyze(trial_home):
    identities=json.loads((HERE/"identity.json").read_bytes())
    prior=HERE.parent/"maze-flower-approach/mac-july"
    parent,old=read_game(prior,"2026-07-23",identities["parent"],identities["parent_agent"])
    trial,rows=read_game(trial_home,"2026-07-23",identities["candidate"],identities["candidate_agent"])
    assert parent["seed"]==trial["seed"] and parent["peak"]==4056
    target=next(r for r in old if r["frame"]==7384)
    prefix,first=opening_agreement(old,rows)
    events=follow(rows,target,trial_home/"pictures")
    peak=max(trial["attempts"],key=lambda a:a["peak"])
    parent_peak=max(parent["attempts"],key=lambda a:a["peak"])
    return dict(seed=trial["seed"],notebook=identities["candidate"],parent=identities["parent"],
                opening_layout_matches=parent["opening_layout"]==trial["opening_layout"],prefix=prefix,first_difference=first,
                delivered=trial["steps"],missing=sorted(set(range(4,12000,4))-{r["frame"] for r in rows}),
                bad_receipts=trial["bad_receipts"],errors=trial["errors"],clean=trial["clean"],peak=peak,parent_peak=parent_peak,
                gateway_score=trial["gateway_score"],raw_score=trial["raw_score"],events=events,
                july_qualified=trial["clean"] and peak["peak"]>parent_peak["peak"] and
                   (peak["peak_floor"]>parent_peak["peak_floor"] or peak["peak_nutrients"]>parent_peak["peak_nutrients"]))


if __name__=="__main__":
    print(json.dumps(analyze(Path(sys.argv[1])),indent=2))
