"""Edit original paired game cameras, with a held frame explaining the first verified click."""
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont, ImageOps

from square_evidence import square_grid

HERE = Path(__file__).resolve().parent
FONTS = HERE.parents[1]/"site/fonts"
PAPER, INK, DIM, LINE = "#f6f3ed", "#17201f", "#495855", "#d2d8d3"
HIGHLIGHT = "#18cfa3"
FPS = 10


@lru_cache(maxsize=12)
def font(size,bold=False):
    return ImageFont.truetype(str(FONTS/("dm-sans-bold.ttf" if bold else "dm-sans.ttf")),size)


class Camera:
    def __init__(self,folder):
        self.folder=folder
        rows=json.loads((folder/"pictures.json").read_bytes())
        self.frames={round(t*20):key for row in rows for t,key in row["recent"]}
        turns=[json.loads(line) for line in (folder/"turns.jsonl").read_bytes().splitlines()]
        self.clicks=[(ack["run_frame"],turns[i-1]["params"]) for i,row in enumerate(turns)
                     if i and (ack:=row["previous"]).get("ok") and turns[i-1]["tool"]=="click"]
        self.seed=json.loads((folder/"practice.json").read_bytes())["seed"]

    @lru_cache(maxsize=6)
    def by_hash(self,key):
        data=(self.folder/"pictures"/(key+".jpg")).read_bytes()
        assert sha256(data).hexdigest()==key
        return Image.open(BytesIO(data)).convert("RGB")

    def image(self,frame):
        return self.by_hash(self.frames[frame])


def panel(canvas,x,camera,frame,label):
    photo=camera.image(frame)
    pic=ImageOps.contain(photo,(568,386),Image.Resampling.LANCZOS)
    d=ImageDraw.Draw(canvas)
    d.rounded_rectangle((x,117,x+590,635),14,fill="#ffffff",outline=LINE,width=1)
    d.text((x+13,132),label,font=font(25,True),fill=INK)
    d.rectangle((x+11,180,x+579,566),fill="#10131a")
    left=x+11+(568-pic.width)//2
    top=180+(386-pic.height)//2
    canvas.paste(pic,(left,top))
    visible=[(t,xy) for t,xy in camera.clicks if t<=frame]
    if visible and frame-visible[-1][0]<5:
        params=visible[-1][1]
        px=left+params["x"]*pic.width/photo.width
        py=top+params["y"]*pic.height/photo.height
        d.ellipse((px-12,py-12,px+12,py+12),outline="#171b1f",width=4)
        d.ellipse((px-10,py-10,px+10,py+10),outline=HIGHLIGHT,width=3)
    count=len(visible)
    d.text((x+14,583),f"{count} delivered click"+("" if count==1 else "s"),font=font(23),fill=DIM)


def compare(left,right,frame,name):
    image=Image.new("RGB",(1280,720),PAPER)
    d=ImageDraw.Draw(image)
    d.text((37,14),"Find the one different shade",font=font(43,True),fill=INK)
    d.text((40,77),name,font=font(22),fill=DIM)
    d.text((1081,76),f"Game {frame/20:04.1f} s",font=font(22,True),fill=INK)
    panel(image,39,left,frame,"Previous notebook")
    panel(image,651,right,frame,"New notebook")
    d.text((41,656),"Original game cameras. Green rings mark clicks the game received.",font=font(22),fill=DIM)
    return image


def explanation(cam,card):
    click=next(c for c in card["checks"] if c["outcome"]=="confirmed new board")
    frame=click["frame"]
    photo=cam.by_hash(click["pre_image"])
    xs,ys,index,_=square_grid(photo)
    odd_y,odd_x=divmod(index,len(xs))
    peer=0 if index else 1
    peer_y,peer_x=divmod(peer,len(xs))
    image=Image.new("RGB",(1280,720),PAPER)
    d=ImageDraw.Draw(image)
    d.text((40,20),"Which tile would you click?",font=font(46,True),fill=INK)
    d.text((42,90),f"Paused at the first tile choice   •   {frame/20:.1f} seconds",font=font(23),fill=DIM)
    board=ImageOps.contain(photo,(666,520),Image.Resampling.LANCZOS)
    ox,oy=40,149
    image.paste(board,(ox,oy))
    for label,(i,j),y in (("Eight tiles",(peer_x,peer_y),179),("One tile",(odd_x,odd_y),382)):
        l,r=xs[i]
        t,b=ys[j]
        cx,cy=(l+r)//2,(t+b)//2
        swatch=photo.crop((cx-12,cy-12,cx+12,cy+12)).resize((104,104),Image.Resampling.NEAREST)
        image.paste(swatch,(755,y+41))
        colors=photo.getpixel((cx,cy))
        d.text((755,y),label,font=font(26,True),fill=INK)
        d.text((882,y+69),"RGB  "+" / ".join(map(str,colors)),font=font(24),fill=DIM)
    cx=(xs[odd_x][0]+xs[odd_x][1])/2
    cy=(ys[odd_y][0]+ys[odd_y][1])/2
    px,py=ox+cx*board.width/photo.width,oy+cy*board.height/photo.height
    d.ellipse((px-17,py-17,px+17,py+17),outline="black",width=5)
    d.ellipse((px-15,py-15,px+15,py+15),outline=HIGHLIGHT,width=3)
    d.text((755,587),"The next picture confirms",font=font(24),fill=INK)
    d.text((755,622),"the game advanced.",font=font(24),fill=INK)
    return image,click["pre_image"]


def render(root,destination):
    cases=(("wide","Faint  /  Development board"),("narrow","Faint  /  Unseen narrow board"),
           ("circles","Color Hunter  /  Independently built game"))
    destination.parent.mkdir(parents=True,exist_ok=True)
    count=0
    counts={}
    record=[]
    with subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1280x720","-r",
                           str(FPS),"-i","-","-an","-c:v","libx264","-threads","2","-crf","18","-preset","veryfast",
                           "-pix_fmt","yuv420p","-movflags","+faststart",str(destination)],stdin=subprocess.PIPE) as enc:
        for case,title in cases:
            left=Camera(root/("selected-"+case))
            right=Camera(root/("development-wide" if case=="wide" else "trial-"+case))
            assert left.seed==right.seed
            counts[case]={"previous_delivered_clicks":len(left.clicks),"new_delivered_clicks":len(right.clicks)}
            spans=[(2,24),(26,106),(566,596)] if case=="wide" else [(2,94),(570,596)]
            for first,last in spans:
                for f in range(first,last+1,2):
                    enc.stdin.write(compare(left,right,f,title).tobytes())
                    count+=1
                record.append({"case":case,"first_s":first/20,"last_s":last/20})
                if case=="wide" and last==24:
                    img,digest=explanation(right,json.loads((HERE/"development-wide.json").read_bytes()))
                    for _ in range(32):
                        enc.stdin.write(img.tobytes())
                    record.append({"case":case,"pause_s":3.2,"image_sha256":digest})
                    count+=32
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError("ffmpeg did not finish")
    return {"bytes":destination.stat().st_size,"sha256":sha256(destination.read_bytes()).hexdigest(),
            "frames":count,"fps":FPS,"seconds":count/FPS,"inputs":counts,"excerpts":record}


if __name__=="__main__":
    print(json.dumps(render(*(Path(s) for s in sys.argv[1:])),indent=2))
