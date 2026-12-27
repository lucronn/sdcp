"""Measure the released recipe reader on seven original post-hover frames, with two paid controls."""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def diagnose(photo, expected_key, point, label):
    from agent import CAVE_RECIPES, CAVE_SITE, cave_ink, cave_tooltip
    from cave_practice import read_scene, cave_number
    data=photo.read_bytes()
    assert sha256(data).hexdigest()==expected_key
    scene,image,hud=read_scene(data,resource_first=False)
    assert scene=="battle" and cave_tooltip(image,point,(8,34),CAVE_SITE)=="site"
    x,y=point[0]+64, point[1]+56
    ink=cave_ink(image.crop((x-2,y-2,x+26,y+13))).convert("1")
    patches=[int.from_bytes(ink.crop((i,j,i+24,j+11)).tobytes(),"big") for i in range(5) for j in range(5)]
    scores=sorted((min((s^p).bit_count() for p in patches),recipe) for recipe,s in CAVE_RECIPES.items())
    (distance,best),(second,_) = scores
    reported=cave_tooltip(image,point,(64,56),CAVE_RECIPES)
    assert reported==(best if distance<=36 and second-distance>=8 else None)
    energy,iron,stone=[cave_number(hud,x) for x in (123,416,749)]
    affordable=(iron>=1 and stone>=6) if label=="power" else (energy>=3 and iron>=2 and stone>=5)
    return dict(photo=expected_key,relative_file=photo.name,visually_transcribed_q=label,
                inventory=[energy,iron,stone],affordable=affordable,reported=reported,
                mismatched_pixels={r:d for d,r in scores},margin=second-distance)


def audit(visits, photos, controls, source):
    sys.path.insert(0,str(source))
    data=json.loads(visits.read_bytes())
    seen=[]
    for v in data["visits"]:
        frame=v["move_frame"]+16
        row,=[r for r in v["pictures"] if r["frame"]==frame]
        photo=photos/f"visit-{v['move_frame']}.jpg"
        # Transcribed from the whole printed Q line in the linked pictures.
        label={(172,284):"power",(140,220):"smelter"}[tuple(v["site"])]
        seen.append(dict(frame=frame,**diagnose(photo,row["photo"],v["hover"],label)))
    paid=[]
    for line in (controls/"turns.jsonl").read_text().splitlines():
        row=json.loads(line)
        if "cave_build_offer" in row:
            p=row["cave_build_offer"]
            paid.append(dict(frame=row["frame"],**diagnose(controls/p["image"],row["image_sha256"],p["point"],p["recipe"])))
    return dict(visits=seen,paid_controls=paid)


if __name__=="__main__":
    print(json.dumps(audit(*map(Path,sys.argv[1:])),indent=2))
