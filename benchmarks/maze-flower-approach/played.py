"""Check a completed July practice against the exact parent and its pictured floor-50 fork."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys


def analyze(study, parent_home, trial_home):
    sys.path.insert(0,str(study.parent/"maze-next-floor"))
    from compare import action,read_game
    from verify import accepted,read_picture
    ids=json.loads((study/"identity.json").read_bytes())
    selected,previous=read_game(parent_home,"2026-07-23",ids["parent"],ids["parent_agent"])
    trial,played=read_game(trial_home,"2026-07-23",ids["candidate"],ids["candidate_agent"])
    assert selected["clean"] and selected["peak"]==4056
    assert trial["seed"]==selected["seed"]
    old={r["frame"]:r for r in previous}
    new={r["frame"]:r for r in played}
    source=old[7336]
    ref_picture=parent_home.parent/"floor-52/floor-50-turn.jpg"
    assert sha256(ref_picture.read_bytes()).hexdigest()==source["image_sha256"]
    original_board,original_hud=read_picture(ref_picture)
    assert (original_board,original_hud)==(source["maze_tiles"],source["hud"])
    prefix=0
    first=None
    for frame in range(4,12000,4):
        a,b=old.get(frame),new.get(frame)
        if not a or not b:
            first={"frame":frame,"parent_received":a is not None,"trial_received":b is not None}
        elif a["image_sha256"] != b["image_sha256"] or action(a)!=action(b):
            first={"frame":frame,"same_picture":a["image_sha256"]==b["image_sha256"],"parent":action(a),"trial":action(b)}
        if first:break
        prefix+=1
    def witnessed(r):
        path=trial_home/"pictures"/(r["image_sha256"]+".jpg")
        assert sha256(path.read_bytes()).hexdigest()==r["image_sha256"]
        tiles,hud=read_picture(path)
        assert tiles==r["maze_tiles"] and hud==r["hud"]
        return dict(frame=r["frame"],picture=r["image_sha256"],cell=tiles.index("@") if "@" in tiles else None,hud=hud)
    occurrences=[]
    for i,row in enumerate(played):
        if row.get("maze_tiles")!=original_board or row.get("hud")!=original_hud or row["tool"]!="press_key":
            continue
        attempt=next(a for a in reversed(trial["attempts"]) if a["start_frame"]<=row["frame"])
        boundary=next((a["start_frame"] for a in trial["attempts"] if a["start_frame"]>row["frame"]),12000)
        follow=[u for u in played[i+1:] if u["frame"]<boundary and u.get("hud") and u.get("maze_tiles")]
        same_floor=[u for u in follow if u["hud"]["floor"]==50]
        settled=next((u for u in same_floor if u["maze_tiles"].count("@")==1 and u["maze_tiles"].index("@")!=247),None)
        meal=next((u for u in same_floor if u["hud"]["nutrients"]>original_hud["nutrients"]),None)
        exit_room=next((u for u in follow if u["hud"]["floor"]==51 and u["maze_tiles"].count("@")==u["maze_tiles"].count(">")==1),None)
        ack=i+1<len(played) and accepted(played[i+1],row)
        occurrences.append(dict(start=witnessed(row),action=action(row),acknowledged=ack,
                                identical_jpeg=row["image_sha256"]==source["image_sha256"],attempt=attempt["ordinal"],
                                arrival=witnessed(settled) if settled else None,pickup=witnessed(meal) if meal else None,
                                next_floor=witnessed(exit_room) if exit_room else None))
    reunion = None
    if occurrences and occurrences[0]["identical_jpeg"] and occurrences[0]["arrival"]:
        different = occurrences[0]["arrival"]["frame"]
        frames = range(different, different + 160, 4)
        joint = next((f for f in frames if f in new and f in old and new[f]["image_sha256"] == old[f]["image_sha256"]
                      and action(new[f]) == action(old[f]) and new[f]["tool"] == "press_key"), None)
        if joint is not None:
            end = joint
            while end + 4 in new and end + 4 in old:
                a, b = old[end + 4], new[end + 4]
                if (a["image_sha256"], action(a)) != (b["image_sha256"], action(b)):
                    break
                end += 4
            def steps(records):
                return [dict(frame=f, cell=records[f]["maze_tiles"].index("@"), key=records[f]["params"]["key"])
                        for f in range(occurrences[0]["start"]["frame"],joint+1,4)
                        if records[f]["tool"] == "press_key"]
            reunion = dict(picture=witnessed(new[joint]), parent_steps=steps(old), trial_steps=steps(new),
                           matched_through_frame=end, matched_pictures_and_controls=(end-joint)//4+1)
    best=lambda r:max(r["attempts"],key=lambda a:a["peak"])
    old_best,new_best=best(selected),best(trial)
    improvement=(new_best["peak_floor"]>old_best["peak_floor"] or new_best["peak_nutrients"]>old_best["peak_nutrients"])
    return dict(notebook=ids["candidate"],parent=ids["parent"],seed=trial["seed"],same_opening_layout=trial["opening_layout"]==selected["opening_layout"],
                prefix=prefix, first_difference=first,
                missing=[f for f in range(4,12000,4) if f not in new],delivered=trial["steps"],
                bad_receipts=trial["bad_receipts"],errors=trial["errors"],peak=new_best,parent_peak=old_best,
                matching_floor_50_actions=occurrences,reunion=reunion,clean=trial["clean"],passed=trial["clean"] and trial["peak"]>4056 and improvement)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    for arg in ("study","parent","trial"):p.add_argument(arg,type=Path)
    a=p.parse_args()
    print(json.dumps(analyze(a.study,a.parent,a.trial),indent=2))
