"""Report the original silhouette and the patch that actually rose on each disputed opening."""
from pathlib import Path
import json,sys
from native import HERE,load


def readings(root,installed):
    sys.path.insert(0,str(installed))
    from agent import component_boxes,game_thumbnail
    from flap_flight import LaunchTrack,flight_material,read_flight
    result={}
    for name in ("april30","may9","may21"):
        folder=root/(name+"-parent")
        packets=load(folder/"pictures.json")
        turns=[json.loads(l) for l in (folder/"turns.jsonl").read_text().splitlines()]
        i=next(n for n,t in enumerate(turns) if t["tool"]=="press_key" and t["params"].get("key")=="Space")
        def im(key):return game_thumbnail((folder/"pictures"/(key+".jpg")).read_bytes(),320)
        start,receipt,decision=packets[i:i+3]
        a,b,c=[im(p["image"]) for p in (start,receipt,decision)]
        silhouette=read_flight(a,component_boxes)
        track=LaunchTrack(start["frame"],flight_material(a,component_boxes),silhouette)
        middle=next(key for stamp,key in decision["recent"] if round(stamp*20)==decision["frame"]-2)
        response=track.response(flight_material(im(middle),component_boxes),flight_material(c,component_boxes))
        if response is None or not turns[i+1]["previous"].get("ok"):
            raise ValueError(f"Missing the photographed response on {name}")
        at_receipt=read_flight(b,component_boxes)
        matches=[p for p in flight_material(b,component_boxes) if track.inside_actor(p,at_receipt)]
        result[name]={"start_frame":start["frame"],"receipt_run_frame":turns[i+1]["previous"]["run_frame"],
            "decision_frame":decision["frame"],"jpeg":[p["image"] for p in (start,receipt,decision)],
            "silhouette_at_start":silhouette[:4],"rising_patch_at_start":track.origin[:4],
            "silhouette_at_receipt":at_receipt[:4] if at_receipt else None,"rising_patch_at_decision":response[:4],
            "matches_both_earlier_sightings":track.origin is track.initial_patch and len(matches)==1
            and bool(track.matches(track.origin,matches[0]))}
    return result


if __name__=="__main__":
    print(json.dumps(readings(*map(Path,sys.argv[1:])),indent=2))
