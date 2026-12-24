"""Grade both sides from native camera files. Register the wider board from its opening pixels."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
from review import review


def read(path):
    return json.loads(path.read_bytes())


def opening(game):
    first = json.loads((game/"turns.jsonl").read_bytes().splitlines()[0])
    path = game/"pictures"/(first["image_sha256"]+".jpg")
    assert sha256(path.read_bytes()).hexdigest() == first["image_sha256"]
    with Image.open(path) as img:
        return np.asarray(img.convert("L"),dtype=float), first["image_sha256"]


def calibrate(reference, game, judge):
    original, source = opening(reference)
    wider, current = opening(game)
    assert original.shape == (800,1000) and wider.shape == (820,1100)
    # Include the existing independent referee's outer cell borders and their corners.
    x, y = judge["x"], judge["y"]
    half = (x[1]-x[0])//2 + 5
    left, top = x[0]-half, y[0]-half
    patch = 255-original[top:y[-1]+half+1, left:x[-1]+half+1]
    image = 255-wider
    h,w = patch.shape
    score = np.fft.irfft2(np.fft.rfft2(image) * np.fft.rfft2(patch,s=image.shape,axes=(0,1)).conj(),
                          s=image.shape,axes=(0,1))[:image.shape[0]-h+1,:image.shape[1]-w+1]
    py,px = np.unravel_index(score.argmax(),score.shape)
    error = np.abs(patch-image[py:py+h,px:px+w])
    ink = patch > 80
    assert np.count_nonzero(ink)>1000 and error.mean()<3 and error[ink].mean()<12
    near_y,near_x = np.where(score >= score.max()*.995)
    assert np.max(abs(near_y-py))<=1 and np.max(abs(near_x-px))<=1
    dx,dy = int(px-left),int(py-top)
    aligned = dict(judge,size=[1100,820],x=[v+dx for v in x],y=[v+dy for v in y])
    return aligned, dict(reference=source,opening=current,dx=dx,dy=dy,ink=int(ink.sum()),
                         mean_abs_error=float(error.mean()),ink_mean_abs_error=float(error[ink].mean()))


def index(game):
    photos, controls = {}, {}
    for p in read(game/"pictures.json"):
        for t, key in p["recent"]+[[p["seconds"],p["image"]]]:
            frame=round(t*20)
            assert photos.setdefault(frame,key)==key
    for line in (game/"turns.jsonl").read_bytes().splitlines():
        r=json.loads(line)
        controls[r["frame"]]=[r["tool"],r["params"]]
    return photos,controls


def common(a,b):
    shared=a.keys() & b.keys()
    changed=sorted(f for f in shared if a[f]!=b[f])
    return dict(shared=len(shared),matched=len(shared)-len(changed),first_changed=next(iter(changed),None),
                only_earlier=sorted(a.keys()-b.keys()),only_revised=sorted(b.keys()-a.keys()))


def grade(root, study, wide):
    pins=read(study/"builds.json")
    games={}
    judges=read(HERE.parents[1]/"judge-cameras.json")
    for name in (("development","transfer","wide") if wide else ("development","transfer")):
        reports={}
        source={}
        for role,pin in pins.items():
            game=root/(name+"-"+role)
            judge=judges.get(name)
            offset=None
            if name=="wide":
                judge,offset=calibrate(root/("development-"+role),game,judges["development"])
            scored=review(game,name,judge=judge)
            assert scored["notebook"]==pin["notebook"] and scored["organizer_status"]=="ok"
            reports[role]={key:scored[key] for key in ("notebook","seed","outcome","terminal_frame","winning_cells",
                          "player_drops","opponent_drops","confirmed_clicks","tools","drawn","seconds","replies",
                          "missing_frames","unresolved","organizer_errors","errors","raw_score","saved_score",
                          "opening","unique_pictures")}
            reports[role]["camera_alignment"]=offset
            source[role]=index(game)
        assert reports["release"]["seed"]==reports["trial"]["seed"]
        reports["photos"]=common(source["release"][0],source["trial"][0])
        reports["actions"]=common(source["release"][1],source["trial"][1])
        games[name]=reports
    return games


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root",type=Path)
    cli.add_argument("--study",type=Path,default=HERE)
    cli.add_argument("--wide",action="store_true")
    args=cli.parse_args()
    print(json.dumps(grade(args.root,args.study,args.wide),indent=2))
