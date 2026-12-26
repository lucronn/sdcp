"""Identify which addition first changes an earlier selected flight action on its original camera."""
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import json
import sys
from trials import HERE, STUDY, BENCH, load


def analyze(originals, parent, sdk):
    sys.path[:0] = [str(parent/"installed"),str(sdk),str(BENCH/"unfamiliar-paddle")]
    from agent import component_boxes,game_thumbnail,round_binding,shared_game_label_reader
    from flap_flight import FlightMark,FlapArc,FlapFlight
    from camera_replay import camera_turns
    from kaggle_evaluation.core.relay import Client
    if load(parent/"package.json") != load(HERE.parent/"package.json"):
        raise ValueError("Use the shared-start parent")
    def no_fast_model(arc,*args):
        fit(arc,*args)
        if arc.gravity is not None:
            arc.gravity=0.
    fit=FlapArc.measure_gravity
    serialize=Client("127.0.0.1").serialize_request
    results={}
    for name in load(HERE.parent/"older-live.json"):
        folder=originals/(name+"-after")
        if load(folder/"practice.json")["notebook_sha256"]!=load(STUDY/"players.json")["selected"]:
            raise ValueError("Unexpected original camera")
        rows=[(turn,SimpleNamespace(**obs)) for turn,_,obs,_,_ in camera_turns(folder,149,serialize)]
        controls=rows[0][1].info["controls"].lower()
        results[name]={}
        for variant,change in (("parent",nullcontext()),("without_color",patch.object(FlightMark,"find",lambda *_:None)),
                               ("without_fast_fall_timing",patch.object(FlapArc,"measure_gravity",no_fast_model))):
            player=FlapFlight("Space",controls,round_binding(controls))
            first=None
            with change:
                for turn,obs in rows:
                    action=player.decide(obs,game_thumbnail,component_boxes,shared_game_label_reader())
                    if action!=(turn["tool"],turn["params"]):
                        first={"frame":turn["frame"],"camera":turn["image_sha256"],"recorded":[turn["tool"],turn["params"]],
                               "replayed":action,"gravity":player.arc.gravity}
                        break
            results[name][variant]={"tested":len(rows) if first is None else 1+rows.index((turn,obs)),
                                    "first_difference":first}
    return results


if __name__=="__main__":
    print(json.dumps(analyze(*map(Path,sys.argv[1:])),indent=2))
