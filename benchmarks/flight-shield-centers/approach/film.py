"""Show synchronized crops of two original flight cameras and the corroborated ring times."""
from argparse import ArgumentParser
from bisect import bisect_right
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import subprocess

from PIL import Image, ImageDraw
from flight_pair import BENCH, HERE, read

STYLE=run_path(str(BENCH/"numbered-tiles/arrow-direction/film.py"))
font=STYLE["font"]
PAPER,INK,DIM,GREEN=(STYLE[k] for k in ("PAPER","INK","DIM","GREEN"))
W,H,FPS=1080,660,20


@lru_cache(maxsize=150)
def picture(path,position):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=path.stem:
        raise ValueError("Wrong game picture")
    with Image.open(BytesIO(raw)) as im:
        x,y=((c+.5)*8 for c in position)
        left=min(max(0,round(x-290)),im.width-580)
        top=min(max(0,round(y-176)),900-352)
        return im.crop((left,top,left+580,top+352)).resize((490,297),Image.Resampling.LANCZOS)


def camera(root):
    maps={round(t*20):root/"pictures"/(k+".jpg") for p in read(root/"pictures.json") for t,k in p["recent"]}
    hud=[(t["frame"],t["cash"],t["ships"]) for t in map(json.loads,(root/"turns.jsonl").read_text().splitlines())
         if isinstance(t.get("cash"),int) and type(t.get("ships")) is int]
    return maps,hud


def film(live,summary,dest):
    roles=("selected","trial")
    cameras=[camera(live/("d-"+r)) for r in roles]
    data=read(summary/"d.json")
    shapes=sorted(data["selected"]["appearances"],key=lambda v:v["first"])
    dest.parent.mkdir(parents=True,exist_ok=True)
    cmd=["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),
         "-i","-","-c:v","libx264","-preset","fast","-crf","18","-pix_fmt","yuv420p","-movflags","+faststart",str(dest)]
    title,head,body,small=font(43,True),font(29,True),font(24),font(20)
    count=0;chapters=[]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as encoder:
        def write(frame):
            nonlocal count
            encoder.stdin.write(frame.tobytes())
            count+=1
        decision=read(HERE/"decision.json")
        start,end=decision["frame"],decision["next_frame"]
        pos=tuple(decision["shield"])
        left=min(max(0,round((pos[0]+.5)*8-290)),1020)
        top=min(max(0,round((pos[1]+.5)*8-176)),548)
        chapters.append(dict(title="The next picture",at=0,start=start,end=end))
        for tick in [start]*30+list(range(start+1,end))+[end]*60:
            canvas=Image.new("RGB",(W,H),PAPER);d=ImageDraw.Draw(canvas)
            d.text((35,17),"Where will the ship be in 0.2 seconds?",font=title,fill=INK)
            d.text((35,77),"The orange circle marks each estimate. Both panels use the same camera.",font=body,fill=DIM)
            for col,label,key,error in ((35,"Copy the last movement","baseline","baseline_error_px"),
                                        (551,"Read the keys already held","estimate","trial_error_px")):
                d.text((col,127),label,font=head,fill=INK)
                canvas.paste(picture(cameras[0][0][tick],pos),(col,185))
                x,y=decision[key]
                px=col+((x+.5)*8-left)*490/580
                py=185+((y+.5)*8-top)*297/352
                d.ellipse((px-12,py-12,px+12,py+12),outline="#ffbd68",width=3)
                caption=(f'{decision[error]:.1f} pixels from the observed center' if tick==end else "Estimated next position")
                d.text((col,507),caption,font=body,fill=INK)
            d.text((35,604),f"Game clock {tick/20:.2f} s     ·     Errors measured on the 200-pixel steering image",font=small,fill=DIM)
            write(canvas)
        for index,shape in enumerate(shapes[:2],1):
            position=tuple(shape["position"])
            found=[]
            for role in roles:
                found.append(next((s["frame"] for s in data[role]["confirmed_shields"]
                                   if tuple(s["position"])==position and s["frame"]>=shape["first"]-10),None))
            anchor=min([v for v in found if v is not None] or [shape["last"]])
            through=max([v for v in found if v is not None] or [shape["last"]])
            first=max(shape["first"],anchor-54)
            last=min(1696,max(through+16,first+45))
            chapters.append(dict(shield=index,at=count/FPS,first_game_frame=first,last_game_frame=last,ring_frames=found))
            for tick in [first]*12+list(range(first,last+1))+[last]*16:
                canvas=Image.new("RGB",(W,H),PAPER);d=ImageDraw.Draw(canvas)
                d.text((34,17),"Arriving at the shield",font=title,fill=INK)
                d.text((35,77),"White icon on the course. A blue ring means the ship collected it.",font=body,fill=DIM)
                d.text((35,127),"Current pilot",font=head,fill=INK)
                d.text((551,127),"Pilot using the held keys",font=head,fill=INK)
                for col,(maps,hud),ev in zip((35,551),cameras,found):
                    canvas.paste(picture(maps[tick],position),(col,185))
                    if ev is not None and tick>=ev:
                        text=f"Shield confirmed at {ev/20:.2f} s";color=GREEN
                    else:
                        text="Shield approach";color=DIM
                    d.text((col,498),text,font=body,fill=color)
                    j=bisect_right([f for f,_,_ in hud],tick)-1
                    if j>=0:
                        _,cash,reserves=hud[j]
                        d.text((col,544),f"${cash:,}     ·     {reserves} ships",font=body,fill=INK)
                d.text((35,614),f"Shield {index}     ·     Mac practice     ·     Game clock {tick/20:.2f} s     ·     Real time",font=small,fill=DIM)
                write(canvas)
        table=Image.new("RGB",(W,H),PAPER);d=ImageDraw.Draw(table)
        d.text((35,30),"What the three flights paid",font=title,fill=INK)
        d.text((35,94),"Best confirmed game balance in 85 seconds",font=body,fill=DIM)
        for x,s in ((35,"Course"),(460,"Current pilot"),(757,"Trial pilot")):
            d.text((x,185),s,font=head,fill=DIM)
        for i,(case,label) in enumerate((("d","Mac · development"),("g","Ubuntu · fresh G"),("h","Ubuntu · fresh H"))):
            pair=read(summary/(case+".json"));y=252+i*85
            d.text((35,y),label,font=head,fill=INK)
            for x,role in ((460,"selected"),(757,"trial")):
                value=pair[role]["best_cash"]
                d.text((x,y),f"${value:,}" if value is not None else "Unconfirmed",font=head,fill=INK)
        amounts=read(summary/"qualification.json")["held_out"]
        old,trial=amounts["selected"],amounts["trial"]
        d.text((35,540),f'On the two fresh courses, shields went from {old["pickups"]} to {trial["pickups"]} and ships lost from {old["reserve_losses"]} to {trial["reserve_losses"]}.',font=body,fill=DIM)
        d.text((35,590),f'Combined game cash went from ${old["best_cash"]:,} to ${trial["best_cash"]:,}.',font=body,fill=INK)
        for _ in range(FPS*4):
            write(table)
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Encoding failed")
    return dict(seconds=count/FPS,frames=count,width=W,height=H,sha256=sha256(dest.read_bytes()).hexdigest(),chapters=chapters)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for name in ("live","summary","destination","receipt"):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    a.receipt.write_text(json.dumps(film(a.live,a.summary,a.destination),indent=2)+"\n")
