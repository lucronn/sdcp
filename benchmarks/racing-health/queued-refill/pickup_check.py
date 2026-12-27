"""Check every actual planning exclusion against the following organizer pictures."""
from collections import Counter
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from unittest.mock import patch

from race import BENCH,HERE


def verify_camera(folder,source,kit):
    from PIL import ImageChops
    sys.path[:0]=[str(source),str(kit)]
    import agent
    from gga.protocol import Observation
    from kaggle_evaluation.core.relay import Client

    pins=json.loads((HERE/"package.json").read_bytes())
    assert sha256((source/"agent.py").read_bytes()).hexdigest()==pins["agent"]
    practice=json.loads((folder/"practice.json").read_bytes())
    assert practice["notebook_sha256"]==pins["notebook"] and practice["game"]=="off_line"
    camera=run_path(str(BENCH/"unfamiliar-paddle/camera_replay.py"))
    serialize=partial(Client.serialize_request,None)
    original=agent.committed_refill_mask
    events=[]
    def capture(mask,previous,car,obs,speed):
        planning=original(mask,previous,car,obs,speed)
        if planning is not mask:
            box=ImageChops.difference(mask,planning).getbbox()
            assert box is not None
            events.append({"frame":obs.frame,"box":box,"player":car,"road_speed":speed,
                           "cadence":obs.info["grid_frames"]})
        return planning

    player=agent.Agent()
    checked=0
    with patch.object(agent,"committed_refill_mask",new=capture):
        for row,context,raw,tools,_ in camera["camera_turns"](folder,practice["steps"],serialize):
            before=len(events)
            obs=Observation(**raw)
            reply=player.step(obs,tools)
            assert [reply.tool,reply.params]==[row["tool"],row["params"]],(folder.name,row["frame"])
            for event in events[before:]:
                assert event["frame"]==row["frame"]
                event.update(request=context["wire_sha256"],image=row["image_sha256"],
                             program=[p for p in obs.program if p["end_frame"]>obs.frame and p["start_frame"]<obs.frame+event["cadence"]])
            checked+=1
    # Only inspect subsequent pictures once every event and reply has been committed.
    frames=camera["verified_pictures"](folder,20,serialize)
    for event in events:
        start=event["frame"]
        assert frames[start]["jpeg"]==event["image"]
        views=[]
        for frame in range(start,start+event["cadence"]+1):
            packet=frames.get(frame)
            car=None
            if packet:
                jpeg=(folder/"pictures"/(packet["jpeg"]+".jpg")).read_bytes()
                assert sha256(jpeg).hexdigest()==packet["jpeg"]
                masks=agent.race_colors(agent.track_image(jpeg))
                car=agent.track_player(masks.car,masks.filled)
            views.append({"frame":frame,"image":packet["jpeg"] if packet else None,"car":car})
        assert views[0]["car"] and list(views[0]["car"])==list(event["player"])
        base=event["player"][2]
        confirmed=next((v for v in views[1:] if v["car"] and v["car"][2]-base>=.15),None)
        event["pictures"]=views
        if confirmed:
            event.update(verdict="visible_rise",confirmed_frame=confirmed["frame"])
        elif any(v["car"] is None for v in views[1:]):
            event["verdict"]="missing_car_reading"
        elif base>.85:
            event["verdict"]="within_15_points_of_full"
        else:
            event["verdict"]="no_visible_rise"
    return {"notebook":pins["notebook"],"seed":practice["seed"],"opening":practice["racing_opening"]["layout_sha256"],
            "reproduced_actions":checked,"events":events,"counts":dict(Counter(e["verdict"] for e in events))}


if __name__=="__main__":
    print(json.dumps(verify_camera(*(Path(p).resolve() for p in sys.argv[1:])),indent=2))
