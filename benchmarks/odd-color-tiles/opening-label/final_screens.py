"""Show all eight final game screens with their real printed status or opening label."""
from pathlib import Path
import json
import sys

from PIL import Image,ImageDraw,ImageOps
from opening_courses import PARENT
from outcomes import read_photo,square_grid
sys.path.insert(0,str(PARENT))
from film import font,PAPER,INK,DIM


def evidence(roots,reports,dest):
    image=Image.new("RGB",(1350,1548),PAPER)
    d=ImageDraw.Draw(image)
    d.text((27,16),"Two boards, two renderers",font=font(42,True),fill=INK)
    d.text((30,77),"Every final picture comes from the first 30-second game at that size.",font=font(23),fill=DIM)
    records={}
    for i,(host,case) in enumerate((("ubuntu","landscape"),("ubuntu","portrait"),("mac","landscape"),("mac","portrait"))):
        for j,role in enumerate(("first","revised")):
            name=role+"-"+case
            root=roots[host]/name
            card=reports[host][name]
            photo=read_photo(root,card["final_image"])
            x,y=30+j*663,125+i*352
            title=("Ubuntu" if host=="ubuntu" else "Mac")+" "+case+"   /   "+("Previous" if role=="first" else "Revised")
            d.text((x,y),title,font=font(24,True),fill=INK)
            well=(x,y+38,x+627,y+226)
            d.rectangle(well,fill="#10141e")
            small=ImageOps.contain(photo,(625,187),Image.Resampling.LANCZOS)
            image.paste(small,(x+(627-small.width)//2,y+38+(188-small.height)//2))
            grid=square_grid(photo)
            if grid is None and card["opening"]["confirmed"]:
                found=next((c for c in reversed(card["checks"]) if c.get("target_box")),None)
                ref=square_grid(read_photo(root,found["pre_image"])) if found else None
                grid=ref
            if grid is not None:
                xs,ys,_,_=grid
                top=max(0,ys[0][0]-65)
                box=(max(0,xs[0][0]-12),top,min(photo.width,xs[-1][1]+12),min(photo.height,top+60))
            else:
                box=card["opening"]["pictured_primary_bounds"]
            if box:
                detail=ImageOps.contain(photo.crop(box),(625,57),Image.Resampling.LANCZOS)
                image.paste(detail,(x,y+238))
            n=card["outcomes"].get("confirmed new board",0)
            d.text((x,y+309),f"{n} independently confirmed tile choices",font=font(20),fill=DIM)
            records[host+"-"+name]={"final_frame":card["last_frame"],"image":card["final_image"],"detail_box":box}
    image.save(dest)
    return records


if __name__=="__main__":
    mac,ubuntu,mac_report,linux_report,out=map(Path,sys.argv[1:])
    print(json.dumps(evidence(dict(mac=mac,ubuntu=ubuntu),dict(mac=json.loads(mac_report.read_bytes()),
          ubuntu=json.loads(linux_report.read_bytes())),out),indent=2))
