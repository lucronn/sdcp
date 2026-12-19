"""Show the actual parent and trial game picture after the competing July arrow."""
import json
from hashlib import sha256
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE=Path(__file__).resolve().parent


def draw_figure():
    report=json.loads((HERE/"mac-july.json").read_bytes())
    source=json.loads((HERE/"opportunity.json").read_bytes())
    event=next(e for e in report["events"] if e["identical_picture"] and e["arrival"] and e["next_floor"])
    prior=HERE.parent/"maze-flower-approach/mac-july/pictures"
    parent_name=source["originals"]["7392"]
    trial_name=event["arrival"]["picture"]
    poses=[(parent_name,source["actual_catch_cell"],"Parent   /   Down",source["actual_entry_charge"],(prior,HERE/"pictures")),
           (trial_name,event["arrival"]["cell"],"Trial   /   "+event["action"][1]["key"].replace("Arrow",""),event["next_floor"]["hud"]["battery"],(HERE/"mac-july/pictures",))]
    canvas=Image.new("RGB",(750,465),"#17232b")
    ink=ImageDraw.Draw(canvas)
    def label(x,y,txt,size,color="white"):
        ink.text((x,y),txt,font=ImageFont.load_default(size=size),fill=color)
    label(18,12,"Catching the same flower from two sides",25)
    for i,(digest,player,title,reserve,folders) in enumerate(poses):
        file=next(folder/(digest+".jpg") for folder in folders if (folder/(digest+".jpg")).is_file())
        assert sha256(file.read_bytes()).hexdigest()==digest
        with Image.open(file) as im:
            im=im.convert("RGB")
            w,h=im.size
            tile=min(w/30,h/22)
            left,top=(w-30*tile)/2,(h-20*tile)/2
            box=(round(left+6*tile),round(top+10*tile),round(left+14*tile),round(top+16*tile))
            crop=im.crop(box).resize((344,258),Image.Resampling.LANCZOS)
        x,y=18+i*371,84
        canvas.paste(crop,(x,y))
        color=("#f3c67a","#83dec3")[i]
        label(x,49,title,20)
        visible=source["choices"]["ArrowDown"]["next_pickups"][0]
        for target,border in ((visible,"white"),(player,color)):
            if target is None:continue
            cx=x+round((left+(target%30+.5)*tile-box[0])*344/(box[2]-box[0]))
            cy=y+round((top+(target//30+.5)*tile-box[1])*258/(box[3]-box[1]))
            ink.ellipse((cx-18,cy-18,cx+18,cy+18),outline=border,width=2)
        label(x,356,f"{reserve} charge entering floor 51",21,color)
    label(18,413,"Original pictures after the two keypresses.",17)
    label(18,439,"The colored ring marks the player. The white ring marks the pickup square.",14,"#c8d4dc")
    canvas.save(HERE/"played-catch.png")


if __name__=="__main__":
    draw_figure()
