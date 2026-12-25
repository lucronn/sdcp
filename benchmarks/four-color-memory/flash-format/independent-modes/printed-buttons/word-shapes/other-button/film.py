"""Show the original buttons, then two real notebook games on the same clock."""
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from PIL import Image, ImageDraw, ImageFont

HERE=Path(__file__).resolve().parent
SITE=next(p for p in HERE.parents if p.name=="benchmarks").parent/"site"
PAPER,INK,GREEN,GRAY="#faf7f0","#182b31","#206b59","#4e5b5b"
SIZE=(1120,632)
FPS=20


@lru_cache
def font(size,bold=False):
    return ImageFont.truetype(str(SITE/"fonts"/("dm-sans-bold.ttf" if bold else "dm-sans.ttf")),size)


def read(path):
    return json.loads(path.read_bytes())


def frames(camera):
    return {round(seconds*20):key for packet in read(camera/"pictures.json") for seconds,key in packet["recent"]}


@lru_cache(maxsize=48)
def photo(folder,key,size):
    path=folder/"pictures"/(key+".jpg")
    assert sha256(path.read_bytes()).hexdigest()==key
    with Image.open(path) as im:
        return im.convert("RGB").resize(size,Image.Resampling.LANCZOS)


def text(draw,point,value,size,bold=False,color=INK):
    draw.text(point,value,font=font(size,bold),fill=color)


def film(before,after,scores,output):
    pair=read(scores)["renamed"]
    optics=read(HERE/"opening.json")
    assert pair["previous"]["opening"]==pair["trial"]["opening"]==optics["opening"]
    b,a=pair["previous"]["rounds"],pair["trial"]["rounds"]
    assert b==0 and a>=3 and len(optics["faces"])==2
    folders=(before,after)
    feeds=[frames(p) for p in folders]
    assert all(list(sorted(group))==list(range(1,597)) for group in feeds)
    with Image.open(before/"pictures"/(optics["opening"]+".jpg")) as original:
        boxes=[r["box"] for r in optics["faces"]]
        crop=original.crop((boxes[0][0]-35,boxes[0][1]-38,boxes[1][2]+35,boxes[1][3]+38))
        opener=crop.resize((crop.width*2,crop.height*2),Image.Resampling.LANCZOS)
    output.parent.mkdir(parents=True,exist_ok=True)
    cmd=["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pixel_format","rgb24","-video_size","1120x632",
         "-framerate",str(FPS),"-i","pipe:","-an","-c:v","libx264","-crf","18","-pix_fmt","yuv420p","-movflags","+faststart",str(output)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as encoder:
        for n in range(16*FPS):
            clock=n/FPS
            canvas=Image.new("RGB",SIZE,PAPER)
            d=ImageDraw.Draw(canvas)
            if clock<4:
                text(d,(34,28),"One fuzzy letter stopped the game.",45,True)
                text(d,(36,100),"The player was asked to start the left-hand mode.",26)
                canvas.paste(opener,((SIZE[0]-opener.width)//2,178))
                text(d,(37,443),"Both readers could read the requested label.",26,True)
                text(d,(37,490),"The earlier reader waited because one letter on the other button was unclear.",23)
                text(d,(37,537),"All five readings agreed on “Lake”. The request said “Field”.",23,color=GREEN)
            else:
                if clock<10:
                    tick=min(596,1+int((clock-4)*20))
                elif clock<14:
                    tick=min(596,517+int((clock-10)*20))
                else:
                    tick=596
                text(d,(30,20),"Two players. The same opening screen.",38,True)
                text(d,(32,79),f"Game clock   {tick/20:.2f} seconds",23,color=GRAY)
                for i,(role,folder,feed) in enumerate(zip(("previous","trial"),folders,feeds)):
                    x=30+i*550
                    text(d,(x,144),("Earlier reader","Revised reader")[i],26,True)
                    canvas.paste(photo(folder,feed[tick],(510,331)),(x,196))
                    completed=sum(r["completed"] and r["last"]<tick for r in pair[role]["camera"]["rounds"])
                    text(d,(x,546),f"{completed} completed rounds",28,True,color=GREEN if i else GRAY)
            encoder.stdin.write(canvas.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Video encoding failed")


if __name__=="__main__":
    film(*(Path(s).resolve() for s in sys.argv[1:]))
