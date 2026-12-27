"""Publish the actual final header and play area of each first run for direct reading."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

from PIL import Image,ImageDraw,ImageOps
from faint_courses import COLOR
sys.path.insert(0,str(COLOR))
from film import DIM,INK,PAPER,font


def render(roots,results,dest,order=("wide","square","original")):
    hosts=("mac","ubuntu")
    canvas=Image.new("RGB",(1260,122+422*len(order)),PAPER)
    d=ImageDraw.Draw(canvas)
    d.text((24,14),"Where each game ended",font=font(38,True),fill=INK)
    d.text((24,69),"Original pictures at 29.8 game seconds. The top strip enlarges the level and hearts.",font=font(21),fill=DIM)
    details={}
    for h,host in enumerate(hosts):
        for c,case in enumerate(order):
            y=112+(h*len(order)+c)*211
            for j,role in enumerate(("selected","revised")):
                name=role+"-"+case
                card=results[host][name]
                folder=roots[host][case=="original"]/name
                image_hash=card["last_image"]
                data=(folder/"pictures"/(image_hash+".jpg")).read_bytes()
                assert sha256(data).hexdigest()==image_hash
                image=Image.open(BytesIO(data)).convert("RGB")
                w,hgt=image.size
                x=24+j*615
                d.text((x,y),f"{host.capitalize()}  /  {case}  /  {role}",font=font(21,True),fill=INK)
                header=(round(w*.61),0,w,min(80,hgt))
                label=ImageOps.contain(image.crop(header),(304,63),Image.Resampling.LANCZOS)
                canvas.paste(label,(x,y+40))
                body=(0,82,w,hgt)
                board=ImageOps.contain(image,(260,150),Image.Resampling.LANCZOS)
                canvas.paste(board,(x+322,y+35))
                if card["outcomes"].get("changed final level without a board"):
                    # This white play area contains the game's own final message.
                    top=82
                    band=image.crop((0,top,w,min(hgt,192))).convert("L")
                    l,t,r,b=band.point(lambda value:255 if value<125 else 0).getbbox()
                    body=(max(0,l-8),top+t-4,min(w,r+30),min(hgt,top+b+4))
                    snippet=ImageOps.contain(image.crop(body),(308,68),Image.Resampling.LANCZOS)
                    canvas.paste(snippet,(x,y+109))
                else:
                    d.text((x,y+125),"Board still visible",font=font(19),fill=DIM)
                details[host+"-"+name]={"image":image_hash,"frame":card["last_frame"],"header_box":header,"detail_box":body}
    canvas.save(dest)
    return details


if __name__=="__main__":
    root=Path(sys.argv[1])
    folders={"mac":(root/"games",root/"known"),"ubuntu":(root/"ubuntu-games",root/"original-ubuntu/ubuntu-games")}
    reports={h:json.loads((root/(h+"-results.json")).read_bytes()) for h in folders}
    if sys.argv[3:]==["--win-check"]:
        cases=("oblong","compact")
    else:
        cases=("wide","square","original")
        for h,report in reports.items():
            original="mac-known.json" if h=="mac" else "original-ubuntu/ubuntu-results.json"
            report.update(json.loads((root/original).read_bytes()))
    print(json.dumps(render(folders,reports,Path(sys.argv[2]),cases),indent=2))
