"""Score the fresh ordinary games from their original camera and input receipts."""
from argparse import ArgumentParser
import json
from pathlib import Path
from statistics import median
import sys

from PIL import Image, ImageDraw

from practice import CASES, HERE, PRIOR
sys.path.insert(0,str(PRIOR))
from compare import labels, opening, read, registered_case
from audit_camera import heading


def unknown(roots, destination):
    known = labels() | read(HERE/"headings.json")
    crops = {}
    for root in roots:
        for jpg in root.glob("april-*/*/*.jpg"):
            with Image.open(jpg) as image:
                key,crop = heading(image)
                if key not in known:
                    crops.setdefault(key,crop)
    if not crops:
        print("Every heading has been transcribed")
        return
    sheet = Image.new("RGB",(840,66*((len(crops)+2)//3)),"#ede8de")
    draw = ImageDraw.Draw(sheet)
    for i,key in enumerate(sorted(crops)):
        x,y = i%3*280,i//3*66
        crop=crops[key]
        crop.thumbnail((272,42),Image.Resampling.LANCZOS)
        sheet.paste(crop,(x,y))
        draw.text((x,y+45),str(i)+"  "+key[:8],fill="black")
    sheet.save(destination)
    destination.with_suffix(".keys").write_text("\n".join(sorted(crops))+"\n")


def score(root):
    levels = labels() | read(HERE/"headings.json")
    builds = read(HERE/"builds.json")
    games = {}
    for name,(mode,viewport,_,_,roles) in CASES.items():
        pair={}
        for role in roles:
            folder = root/(name+"-"+role)
            row = registered_case(folder,mode,role,levels,builds)
            first = opening(folder,mode.title()+" Mode")
            assert row["opening"]==first["opening"]
            with Image.open(folder/"pictures"/(row["opening"]+".jpg")) as im:
                assert list(im.size)==viewport
            packets = read(folder/"pictures.json")
            turns = [json.loads(line) for line in (folder/"turns.jsonl").read_bytes().splitlines()]
            last=None
            changed=[]
            for packet,turn in zip(packets,turns,strict=True):
                keys=[k for _,k in packet["recent"]]
                if last is not None and any(k!=last for k in keys):
                    changed.append(turn["relay_ms"])
                last=keys[-1]
            row.update(first_reply=first, median_relay_ms=median(t["relay_ms"] for t in turns),
                       changed_callbacks=len(changed), median_changed_relay_ms=median(changed) if changed else None)
            pair[role]=row
        assert len({(r["seed"],r["opening"]) for r in pair.values()})==1
        games[name]=pair
    assert len({(pair["trial"]["seed"],pair["trial"]["opening"]) for pair in games.values()})==1
    return games


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("roots",nargs="+",type=Path)
    cli.add_argument("--sheet",type=Path)
    cli.add_argument("--host",choices=("mac","ubuntu"))
    cli.add_argument("--write",action="store_true")
    a=cli.parse_args()
    if a.sheet:
        unknown(a.roots,a.sheet)
    else:
        root,=a.roots
        rows=score(root)
        target=HERE/("fresh-"+a.host+".json")
        if a.write:
            target.write_text(json.dumps(rows,indent=2)+"\n")
        else:
            assert read(target)==json.loads(json.dumps(rows))
        print({case:{role:(row["completed"],row["frames"],row["decisions"],row["median_changed_relay_ms"])
                        for role,row in pair.items()} for case,pair in rows.items()})
