"""Present paired Ubuntu cameras and the original button crop at the game's first decision."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image,ImageDraw,ImageOps

from opening_courses import PARENT
sys.path.insert(0,str(PARENT))
from film import Camera,DIM,font,INK,PAPER,panel


def pair(cameras,cards,case,frame):
    canvas=Image.new("RGB",(1280,720),PAPER)
    draw=ImageDraw.Draw(canvas)
    draw.text((38,14),"Can the notebook get past Play?",font=font(42,True),fill=INK)
    size="712 × 694" if case=="landscape" else "516 × 804"
    draw.text((40,78),"Ubuntu   /   "+size+"   /   Same game and seed",font=font(21),fill=DIM)
    draw.text((1060,76),f"Game {frame/20:.1f} s",font=font(23,True),fill=INK)
    for i,(cam,card) in enumerate(zip(cameras,cards)):
        x=38+612*i
        panel(canvas,x,cam,frame,("Previous reader","Revised reader")[i])
        count=sum(c["outcome"]=="confirmed new board" and c["post_frame"]<=frame for c in card["checks"])
        draw.text((x+16,650),f"{count} verified tile choice"+("" if count==1 else "s"),font=font(22,True),fill=INK)
    return canvas


def explain(cam,card):
    opening=card["opening"]
    photo=cam.by_hash(opening["first_image"])
    l,t,r,b=opening["pictured_primary_bounds"]
    crop=photo.crop((l-4,t-4,r+4,b+4))
    canvas=Image.new("RGB",(1280,720),PAPER)
    draw=ImageDraw.Draw(canvas)
    draw.text((42,28),"What changed at the opening screen?",font=font(42,True),fill=INK)
    draw.text((43,94),"Same Ubuntu camera picture   /   First decision",font=font(23),fill=DIM)
    small=ImageOps.contain(photo,(553,462),Image.Resampling.LANCZOS)
    x,y=42+(553-small.width)//2,173+(462-small.height)//2
    canvas.paste(small,(x,y))
    sx,sy=small.width/photo.width,small.height/photo.height
    draw.rectangle((x+l*sx,y+t*sy,x+r*sx,y+b*sy),outline="#13cb9b",width=3)
    draw.text((645,183),"Read the words inside the button",font=font(27,True),fill=INK)
    zoom=ImageOps.contain(crop,(560,119),Image.Resampling.NEAREST)
    canvas.paste(zoom,(646,254))
    draw.text((646,393),"The revised reader checks the complete",font=font(24),fill=DIM)
    draw.text((646,432),"label at two sizes before it clicks.",font=font(24),fill=DIM)
    draw.text((646,537),f"First grid visible at {opening['first_grid_s']:.2f} seconds",font=font(24,True),fill=INK)
    return canvas


def render(root,report,destination):
    results=json.loads(report.read_bytes())
    destination.parent.mkdir(parents=True,exist_ok=True)
    frames=0
    edits=[]
    with subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1280x720","-r","10",
                           "-i","-","-an","-c:v","libx264","-threads","2","-preset","veryfast","-crf","18","-pix_fmt","yuv420p",
                           "-movflags","+faststart",str(destination)],stdin=subprocess.PIPE) as encoder:
        for case in ("landscape","portrait"):
            names=[r+"-"+case for r in ("first","revised")]
            cams=[Camera(root/n) for n in names]
            cards=[results[n] for n in names]
            assert cams[0].seed==cams[1].seed
            for first,last in ((2,4),(6,104),(568,596)):
                for frame in range(first,last+1,2):
                    encoder.stdin.write(pair(cams,cards,case,frame).tobytes())
                    frames+=1
                edits.append({"case":case,"first_frame":first,"last_frame":last})
                if case=="landscape" and last==4 and cards[1]["opening"]["confirmed"]:
                    still=explain(cams[1],cards[1]).tobytes()
                    for _ in range(33):
                        encoder.stdin.write(still)
                    frames+=33
                    edits.append({"case":case,"held_s":3.3,"image":cards[1]["opening"]["first_image"]})
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Video encoding failed")
    return {"sha256":sha256(destination.read_bytes()).hexdigest(),"bytes":destination.stat().st_size,
            "fps":10,"frames":frames,"seconds":frames/10,"host":"Ubuntu","edits":edits}


if __name__=="__main__":
    print(json.dumps(render(*(Path(arg) for arg in sys.argv[1:])),indent=2))
