"""Render the actual April purchase opportunity on the two independent game clocks."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from PIL import Image,ImageDraw

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"first-visible-offer"))
from importlib.util import module_from_spec,spec_from_file_location
spec=spec_from_file_location("prior_cave_film",HERE.parent/"first-visible-offer/film.py")
module=module_from_spec(spec)
spec.loader.exec_module(module)
font=module.font


def render(april,source,destination):
    sys.path.insert(0,str(source))
    from cave_practice import read_scene,cave_number
    turns={k:{r["frame"]:r for r in map(json.loads,(april/k/"turns.jsonl").read_text().splitlines())}
           for k in ("parent","trial")}
    roles=(("parent","Original reader"),("trial","Full price reader"))
    ink,muted,gold,mint="#ECF3EE","#B3C3C3","#F3CE88","#92E8C6"
    title,heading,body,small=font(40,True),font(27,True),font(22),font(17)
    command=["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1280x720","-r","20",
             "-i","-","-an","-c:v","libx264","-preset","fast","-crf","18","-pix_fmt","yuv420p",
             "-movflags","+faststart",str(destination)]
    records=[]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as proc:
        for f in range(1228,1293,4):
            canvas=Image.new("RGB",(1280,720),"#10191A")
            d=ImageDraw.Draw(canvas)
            d.text((32,20),"Reading the generator price",font=title,fill=ink)
            d.text((34,79),"Cavebots  /  Same April map, same purchase timing",font=body,fill=muted)
            d.text((1246,52),f"{f/20:.1f} s",font=heading,fill=gold,anchor="rm")
            receipts={}
            for i,(name,label) in enumerate(roles):
                row=turns[name][f]
                path=april/name/f"decision-{f}.jpg"
                data=path.read_bytes()
                assert sha256(data).hexdigest()==row["image_sha256"]
                scene,_,hud=read_scene(data)
                stone=cave_number(hud,749)
                assert scene=="battle" and stone is not None
                x=33+i*621
                d.text((x,126),label,font=heading,fill=ink)
                with Image.open(path) as source_picture:
                    assert source_picture.size==(1600,900)
                    panel=source_picture.crop((238,375,977,757)).resize((592,306),Image.Resampling.LANCZOS)
                    canvas.paste(panel,(x,175))
                    d.rectangle((x,486,x+591,568),fill="#182525")
                    balance=source_picture.crop((1084,818,1334,894)).resize((200,61),Image.Resampling.LANCZOS)
                    canvas.paste(balance,(x+8,496))
                msg="Inspecting site"
                if f>=1256:
                    msg="Dig ordered" if name=="parent" else ("Q pressed" if f<1264 else "Six stone paid")
                if f<1240:
                    msg="Mining"
                d.text((x+576,528),msg,font=body,fill=mint if name=="trial" and f>=1256 else ink,anchor="rm")
                receipts[name]=dict(photo=row["image_sha256"],stone=stone,tool=row["tool"])
            d.line((33,595,1246,595),fill="#435751",width=2)
            if f<1236: caption="Both miners still need one iron. Each stone counter is below its game."
            elif f<1252: caption="The miner has the one iron and six stone needed for a generator."
            elif f<1256: caption="Both pictures show the offer. The short label reader cannot identify it."
            elif f<1264: caption="On the same picture, the original orders a dig. The full price reader presses Q."
            else: caption="The new player’s stone falls from 23 to 17. The generator is paid for."
            d.text((34,617),caption,font=body,fill=ink)
            d.text((34,675),"Original game pictures and counters  /  quarter speed",font=small,fill=muted)
            pixels=canvas.tobytes()
            for _ in range(16): proc.stdin.write(pixels)
            records.append(dict(frame=f,**receipts))
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Could not encode the comparison")
    return records


if __name__=="__main__":
    print(json.dumps(render(*map(Path,sys.argv[1:])),indent=2))
