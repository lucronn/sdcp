"""Present and identify the last original picture from each independent game."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

from PIL import Image,ImageDraw,ImageOps
from film import font,INK,PAPER,DIM


def make(root,dest,development=False):
    sheet=Image.new("RGB",(1280,1200),PAPER)
    d=ImageDraw.Draw(sheet)
    d.text((32,16),"Where each notebook finished",font=font(40,True),fill=INK)
    cards=[]
    for j,case in enumerate(("wide","narrow","circles")):
        y=84+365*j
        for i,role in enumerate(("selected","trial")):
            x=30+625*i
            name=role+"-"+case
            folder=root/("development-wide" if development and name=="trial-wide" else name)
            rows=[json.loads(l) for l in (folder/"turns.jsonl").read_bytes().splitlines()]
            last=rows[-1]
            key=last["image_sha256"]
            data=(folder/"pictures"/(key+".jpg")).read_bytes()
            assert sha256(data).hexdigest()==key
            img=Image.open(BytesIO(data)).convert("RGB")
            label={"wide":"Faint, wide board","narrow":"Faint, narrow board","circles":"Color Hunter"}[case]
            d.text((x,y),label+"   /   "+("Previous" if i==0 else "New"),font=font(22,True),fill=INK)
            well=(x,y+38,x+600,y+239)
            d.rectangle(well,fill="#11151c")
            thumbnail=ImageOps.contain(img,(594,199),Image.Resampling.LANCZOS)
            sheet.paste(thumbnail,(x+(600-thumbnail.width)//2,y+39+(199-thumbnail.height)//2))
            w,h=img.size
            count=sum(row["tool"]=="click" for row in rows[:-1])
            box=None
            if case=="circles":
                box=(round(w*.75),0,w,round(h*.13))
            elif count:
                box=((round(w*.156),0,round(w*.84),round(h*.108)) if case=="wide"
                     else (0,round(h*.145),w,round(h*.212)))
            if box:
                detail=ImageOps.contain(img.crop(box),(600,70),Image.Resampling.LANCZOS)
                sheet.paste(detail,(x,y+251))
            d.text((x,y+323),f"{last['seconds']:.1f} seconds   /   {count} delivered clicks",font=font(19),fill=DIM)
            cards.append({"game":name,"sha256":key,"seconds":last["seconds"],"frame":last["frame"],"crop":box})
    sheet.save(dest)
    return cards


if __name__=="__main__":
    print(json.dumps(make(Path(sys.argv[1]),Path(sys.argv[2]),"--development" in sys.argv),indent=2))
