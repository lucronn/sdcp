"""Recheck a recorded overlapping turn and whether the revised reader waits on the same camera."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace


def inspect(source, game, frame):
    sys.path.insert(0,str(source))
    from agent import game_thumbnail
    from corridor import MazeSurvey, scene_bounds, settled_camera
    packets=json.loads((game/"pictures.json").read_bytes())
    turns=[json.loads(row) for row in (game/"turns.jsonl").read_bytes().splitlines()]
    rows=list(zip(packets,turns,strict=True))
    stop=next(index for index,(p,_) in enumerate(rows) if p["frame"]==frame)
    start=next(i for i in range(stop-1,-1,-1) if rows[i][1]["tool"]=="sequence")
    survey=MazeSurvey()
    def photograph(key):
        jpeg=(game/"pictures"/(key+".jpg")).read_bytes()
        assert sha256(jpeg).hexdigest()==key
        return jpeg
    def obs(packet,turn):
        assert packet["image"]==turn["image_sha256"] and turn["frame"]==packet["frame"]
        return SimpleNamespace(frame=packet["frame"],elapsed_s=packet["seconds"],info=packets[0]["info"],
                               frames=[(t,photograph(key)) for t,key in packet["recent"]],
                               image=photograph(packet["image"]),held=packet["held"],last_action=turn["previous"])
    first,action=rows[start]
    original=action["params"]["steps"][0]
    picture=obs(first,action)
    thumb=game_thumbnail(picture.image,480)
    survey.box,survey.thumbnail_size=scene_bounds(thumb),thumb.size
    assert survey.pulse(picture,original["keys"][0],original["duration_frames"])==(action["tool"],action["params"])
    for packet,turn in rows[start+1:stop+1]:
        picture=obs(packet,turn)
        pending=survey.movement_pending(picture,picture.last_action)
    first_frame,last_frame=picture.frames[-2:]
    stable=settled_camera(first_frame[1],last_frame[1],survey.box,survey.thumbnail_size)
    return {"recording":game.name,"request_frame":first["frame"],"request":original,
            "decision_frame":picture.frame,"seconds":picture.elapsed_s,"held":picture.held["keys"],
            "original_decision":[turn["tool"],turn["params"]],"guard_requires_wait":pending,
            "last_two_camera_times":[first_frame[0],last_frame[0]],"camera_still":bool(stable),
            "original_image":packet["image"]}

if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path)
    parser.add_argument("game",type=Path)
    parser.add_argument("frame",type=int)
    args=parser.parse_args()
    print(json.dumps(inspect(args.source.resolve(),args.game,args.frame),indent=2))
