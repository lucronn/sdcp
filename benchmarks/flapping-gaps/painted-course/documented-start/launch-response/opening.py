"""Replay the actual flight policy and report the pictured actor for the opening decisions."""
from pathlib import Path
from types import SimpleNamespace
import json
import sys


def opening(installed, folder):
    sys.path.insert(0,str(installed))
    from agent import component_boxes,game_thumbnail,round_binding,shared_game_label_reader
    from flap_flight import FlapFlight,read_flight
    from thrust_flight import field_bounds
    packets = json.loads((folder/"pictures.json").read_bytes())
    turns = [json.loads(s) for s in (folder/"turns.jsonl").read_text().splitlines()]
    info = packets[0]["info"]
    controls = info["controls"].lower()
    flight = FlapFlight("Space",controls,round_binding(controls))
    result = {}
    def jpg(key):
        return (folder/"pictures"/(key+".jpg")).read_bytes()
    for p,turn in zip(packets[:6],turns[:6],strict=True):
        raw = jpg(p["image"])
        image = game_thumbnail(raw,320)
        l,t,_,_ = field_bounds(image)
        obs = SimpleNamespace(info=info,elapsed_s=turn["seconds"],image=raw,
            frames=[(stamp,jpg(k)) for stamp,k in p["recent"]],last_action=turn["previous"])
        old_shape = read_flight(image,component_boxes,flight.x)
        action = flight.decide(obs,game_thumbnail,component_boxes,shared_game_label_reader())
        if action != (turn["tool"],turn["params"]):
            raise ValueError(f"Policy and captured notebook disagree on frame {turn['frame']}")
        track = getattr(flight,"launch_track",None)
        body = track.body if track and track.correcting else old_shape
        if flight.last_y is None:
            body = None
        box = None
        if body is not None:
            x,y,w,h = (flight.x,flight.last_y,*body[2:4])
            box = [round((l+x-w/2)*info["width"]/image.width),round((t+y-h/2)*info["height"]/image.height),
                   round((l+x+w/2)*info["width"]/image.width),round((t+y+h/2)*info["height"]/image.height)]
        result[turn["frame"]] = {"camera":p["image"],"actor_box_native":box,"input":action}
    return result


if __name__ == "__main__":
    print(json.dumps(opening(*map(Path,sys.argv[1:])),indent=2))
