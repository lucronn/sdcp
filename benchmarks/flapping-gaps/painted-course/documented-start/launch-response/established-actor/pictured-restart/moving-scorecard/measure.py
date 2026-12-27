"""Recount each life and compare the frozen notebook with its actual organizer replies."""
from hashlib import sha256
from pathlib import Path
from runpy import run_path
from types import SimpleNamespace
import json
import sys

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
cases = run_path(str(HERE / "native.py"))
CASES, BENCH = cases["CASES"], cases["BENCH"]
sys.path[:0] = [str(HERE.parent),str(BENCH / "unfamiliar-paddle")]
from report import load, score, split, references, templates
from ending import ink
from camera_replay import camera_turns


def normal_ink(raw):
    plane = Image.fromarray(ink(raw).astype(np.uint8)*255).resize((192,64),Image.Resampling.BOX)
    return np.asarray(plane)>112


def overlap(image, reference):
    def shifted(dx,dy):
        base = np.roll(reference,(dy,dx),axis=(0,1))
        return float(np.count_nonzero(base & image) / max(1,np.count_nonzero(base | image)))
    return max(shifted(dx,dy) for dx in range(-2,3) for dy in range(-2,3))


def decisions(folder, result, kit, installed, reference, *, study=HERE):
    sys.path[:0] = [str(kit),str(installed)]
    if (installed/"flap_flight.py").read_bytes()!=(study/"flap_flight.py").read_bytes():
        raise ValueError("Wrong revision of the installed policy")
    from agent import component_boxes, game_thumbnail, round_binding, shared_game_label_reader
    from flap_flight import FlapFlight, flap_key, flight_end_heading
    from kaggle_evaluation.core.relay import Client

    class RecordedFlight(FlapFlight):
        def scorecard_visible(self, *args):
            self.read_heading = super().scorecard_visible(*args)
            return self.read_heading

    player = None
    commands = []
    seen = {}
    for turn, _, packet, _, _ in camera_turns(folder,result["decisions"],Client("127.0.0.1").serialize_request):
        obs = SimpleNamespace(**packet)
        if player is None:
            controls = obs.info["controls"].lower()
            player = RecordedFlight(flap_key(controls,obs.info["description"].lower()),controls,round_binding(controls))
        player.read_heading = False
        action = player.decide(obs,game_thumbnail,component_boxes,shared_game_label_reader())
        if action != (turn["tool"],turn["params"]):
            raise ValueError(f"Control differs from actual participant at {folder.name} {turn['frame']}")
        seen[turn["frame"]] = turn
        if player.read_heading:
            if action != ("press_key",{"key":player.retry}):
                raise ValueError("Heading did not request its documented retry")
            view=game_thumbnail(obs.image,480)
            box=flight_end_heading(view,component_boxes)
            if box is None:
                raise ValueError("Lost the pictured heading")
            commands.append(dict(frame=turn["frame"],jpeg=turn["image_sha256"],
                                 view=list(view.size),box=list(box),
                                 independent_heading_overlap=overlap(normal_ink(obs.image),reference)))
    for c in commands:
        receipt=seen.get(c["frame"]+4,{}).get("previous",{})
        c["accepted_frame"] = (receipt.get("run_frame") if receipt.get("ok") and receipt.get("tool")=="press_key" else None)
        c["following_title"] = next((w["start"] for w in result["titles"] if c["frame"]<w["start"]<=c["frame"]+12),None)
    return dict(matched_live_decisions=len(seen),scorecard_requests=commands)


def measure(platform,root,kit,old_linux,old_mac,original,candidate,*,study=HERE,cases=CASES,reference_folder=None):
    sys.path.insert(0,str(kit))
    from kaggle_evaluation.core.relay import Client
    serialize = Client("127.0.0.1").serialize_request
    refs = references(old_linux,old_mac) if platform=="ubuntu" else templates(old_mac)
    example = reference_folder or (original/"july2-revised" if platform=="ubuntu" else root/"july14-parent")
    last = load(example/"pictures.json")[-1]["image"]
    raw = (example/"pictures"/(last+".jpg")).read_bytes()
    if sha256(raw).hexdigest()!=last:
        raise ValueError("Invalid heading photograph")
    reference = normal_ink(raw)
    results = {}
    for name,day,salt,_ in (cases if platform=="ubuntu" else cases[1:2]):
        seconds=60 if name.startswith("july") else 45
        pair=[]
        for role,package in (("parent",study.parent),("revised",study)):
            f=root/f"{name}-{role}"
            record=load(f/"practice.json")
            if (record["practice_date"],record["practice_seed_salt"],record["notebook_sha256"]) != (
                    day,salt,load(package/"package.json")["notebook"]):
                raise ValueError(f"Invalid comparison on {name}")
            pair.append(score(f,refs,serialize,seconds))
        a,b=pair
        if a[0]["seed"]!=b[0]["seed"] or a[2][1]!=b[2][1]:
            raise ValueError(f"Mismatched opening on {name}")
        out=dict(parent=a[0],revised=b[0],first_different_action=split(a,b),
                 matching_pictures=sum(a[2][i]==key for i,key in b[2].items()))
        out["recognition"]=decisions(root/(name+"-revised"),b[0],kit,candidate/"installed",reference,study=study)
        out["recognition"]["reference_jpeg"]=last
        if platform=="ubuntu" and name.startswith("july"):
            old=score(original/(name+"-revised"),refs,serialize,60)
            out["original_parent_match"]=dict(pictures=sum(a[2][i]==old[2][i] for i in a[2]),
                  actions=sum((v["tool"],v["params"])==(old[1][i]["tool"],old[1][i]["params"]) for i,v in a[1].items()))
        results[name]=out
    return results


if __name__=="__main__":
    print(json.dumps(measure(sys.argv[1],*map(Path,sys.argv[2:])),indent=2))
