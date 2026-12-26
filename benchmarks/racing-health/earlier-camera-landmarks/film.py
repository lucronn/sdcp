"""Show the first six-second run of consecutive prior-picture checks on the recorded stock course."""
import argparse
from collections import defaultdict
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from statistics import median
import subprocess
import sys
from PIL import Image, ImageDraw, ImageFont
from benchmark import read
import json

HERE=Path(__file__).resolve().parent
FPS=20
W,H=1440,810
BG="#111d25"; WHITE="#f7f3e7"; DIM="#b9c6c9"; AMBER="#ffb95f"; GREEN="#bfee8c"; PANEL="#1e3037"

@lru_cache()
def font(size,bold=False):
    return ImageFont.truetype(str(HERE.parents[2]/"site/fonts"/("dm-sans-bold.ttf" if bold else "dm-sans.ttf")),size)


def text(d,x,y,s,size=27,ink=WHITE,bold=False,anchor="lt"):
    d.text((x,y),str(s),font=font(size,bold),fill=ink,anchor=anchor)


class Replay:
    def __init__(self,root,source):
        sys.path.insert(0,str(source))
        from agent import track_image
        self.track_image=track_image
        self.game=root/"cameras/stock-release"
        records=read(root/"evidence/stock-trial.json")["landmarks"]
        control=read(root/"evidence/stock-release.json")["landmarks"]
        assert records==control
        rows=defaultdict(list)
        for f,key,boxes in records:rows[f].append((key,boxes))
        # Select the first six consecutive seconds in which every four-frame request read history.
        first=next(f for f in sorted(rows) if all(f+i in rows for i in range(0,120,4)))
        self.turns=[]
        for line in (self.game/"packets.jsonl").read_bytes().splitlines():
            p=json.loads(line);f=p["frame"]
            if first<=f<first+120:
                t,key=p["frames"][-2]
                assert key==rows[f][0][0]
                self.turns.append((f,round(t*p["info"]["fps"]),key,rows[f][0][1]))
        assert len(self.turns)==30
        self.sample=next(r for r in self.turns if 3<=len(r[3])<=8)

    @lru_cache(maxsize=64)
    def field(self,key):
        raw=(self.game/"pictures"/(key+".jpg")).read_bytes()
        assert sha256(raw).hexdigest()==key
        image=self.track_image(raw)
        assert image.size==(256,256)
        return image

    def road(self,im,r,spotlight=False):
        d=ImageDraw.Draw(im);f,prior,key,boxes=r
        size=390
        source=self.field(key)
        y=207
        text(d,65,155,"Earlier camera picture",29,AMBER,True)
        text(d,549,155,"Boxes returned by the trial",29,GREEN,True)
        im.paste(source.resize((size,size),Image.Resampling.NEAREST),(65,y))
        out=Image.new("RGB",(256,256),"#152930"); pen=ImageDraw.Draw(out)
        for l,t,rr,b in boxes:pen.rectangle((l,t,rr-1,b-1),outline=GREEN,width=2)
        im.paste(out.resize((size,size),Image.Resampling.NEAREST),(548,y))
        for x in [65,548]:d.rectangle((x-1,y-1,x+size,y+size),outline="#819397",width=1)
        text(d,1004,211,"DECISION",21,DIM,True);text(d,1001,247,f"{f/20:.2f} s",50,WHITE,True)
        text(d,1004,326,"INPUT PHOTO",21,DIM,True);text(d,1001,360,f"frame {prior}",38)
        text(d,1004,429,"ORANGE OBSTACLES",21,DIM,True);text(d,1000,463,str(len(boxes)),74,GREEN,True)
        text(d,65,622,"Old reader",29,AMBER,True)
        text(d,65,665,"RGB image → channel images → boxes",26)
        text(d,597,622,"New reader",29,GREEN,True)
        text(d,597,665,"JPEG decode buffer → native box scanner",26)
        d.line((65,730,1375,730),fill="#52646a",width=2)
        text(d,65,749,"Same JPEG. Same resampling. Every box in this sequence matches the original reader.",25,DIM)

    def example(self,index):
        s=index/FPS
        if s<3:r=self.sample
        elif s<9:r=self.turns[min(29,int((s-3)*5))]
        else:r=self.sample
        im=Image.new("RGB",(W,H),BG);d=ImageDraw.Draw(im)
        text(d,64,36,"OFF LINE   /   CONTEST CAMERA",23,AMBER,True)
        title="What changed inside the racer?" if s<3 else ("Six seconds on the road" if s<9 else "What came back from the picture")
        text(d,60,76,title,52,WHITE,True)
        if s<9:self.road(im,r);return im
        f,prior,key,boxes=r
        self.road(im,r)
        d.rectangle((65,605,1377,728),fill=BG)
        text(d,65,626,"First three measured boxes",29,GREEN,True)
        text(d,65,682,"   •   ".join("("+", ".join(map(str,box))+")" for box in boxes[:3]),27)
        text(d,1065,670,"left, top, right, bottom",23,DIM)
        return im


def results(mac,ubuntu,live):
    im=Image.new("RGB",(W,H),BG);d=ImageDraw.Draw(im)
    text(d,65,40,"TEN-MINUTE CONTROL   /   FOUR TIMING RUNS PER DRIVER AND HOST",22,AMBER,True)
    text(d,61,87,"CPU time to make 2,999 decisions",52,WHITE,True)
    for i,(system,data) in enumerate((("Mac · Apple Silicon",mac),("Ubuntu · x86-64",ubuntu))):
        x=68+i*700
        costs=data["median_cpu_ms"];r,t=costs["release"]/1000,costs["trial"]/1000
        text(d,x,218,system,37,WHITE,True)
        text(d,x,302,f"Previous   {r:.2f} s",28,AMBER,True)
        scale=530/max(r,t)
        d.rectangle((x,345,x+round(r*scale),370),fill=AMBER)
        text(d,x,415,f"Direct boxes   {t:.2f} s",28,GREEN,True)
        d.rectangle((x,459,x+round(t*scale),484),fill=GREEN)
        pct=data["reduction_percent"]
        text(d,x,533,f"{abs(pct):.1f}% {'less' if pct>=0 else 'more'} CPU",39,WHITE,True)
    d.line((65,633,1373,633),fill="#52646a",width=2)
    n=sum(c["turns"] for c in mac["games"].values())
    text(d,65,666,f"All {n:,} steering decisions matched on the two archived roads.",31)
    text(d,65,729,f"Separate two-minute Linux race   /   {live['score']['release']} points before, {live['score']['trial']} after.",26,DIM)
    return im


def paired_results(data):
    im=Image.new("RGB",(W,H),BG);d=ImageDraw.Draw(im)
    text(d,65,40,"FOLLOW-UP   /   SAME LINUX CPU, ALTERNATING PLAYER ORDER",22,AMBER,True)
    text(d,61,87,"Sixteen steering requests at a time",51,WHITE,True)
    text(d,65,180,"Both notebooks replay the same 2,999 decisions on each CPU.",30,DIM)
    for i,run in enumerate(data["runs"]):
        y=260+i*74
        a,b=[run["totals"][role]["step_ns"]/1e9 for role in ("release","trial")]
        pct=100*(b/a-1)
        who="previous reader" if run["initial_order"][0]=="release" else "trial"
        text(d,65,y,f"CPU {run['core']}   /   {who} first",30,WHITE,True)
        text(d,661,y,f"{a:.2f} s → {b:.2f} s",30)
        text(d,1080,y,f"{abs(pct):.1f}% {'less' if pct<0 else 'more'} CPU",29,GREEN if pct<0 else AMBER,True)
    d.line((65,619,1375,619),fill="#52646a",width=2)
    text(d,65,655,"The first Ubuntu result missed the selection target.",37,WHITE,True)
    text(d,65,718,"The previous contest notebook stays selected.",29,DIM)
    return im


def one_process(data):
    im=Image.new("RGB",(W,H),BG);d=ImageDraw.Draw(im)
    text(d,65,40,"SECOND FOLLOW-UP   /   ORIGINAL GAME PICTURES",22,AMBER,True)
    text(d,61,87,"Same process. Two readers.",56,WHITE,True)
    text(d,65,192,"Switch the reader on each request. Keep both player states and the decoder in the same process.",25,DIM)
    for x,field,label in ((65,"reader_ns","Earlier-frame reader"),(760,"step_ns","Complete decision")):
        differences=[100*(1-r["totals"]["trial"][field]/r["totals"]["release"][field]) for r in data["runs"]]
        value=median(differences);count=sum(n>0 for n in differences)
        text(d,x,300,label,38,WHITE,True)
        text(d,x,381,f"{abs(value):.1f}%",80,GREEN if value>=0 else AMBER,True)
        text(d,x,494,"less CPU" if value>=0 else "more CPU",36,WHITE,True)
        text(d,x,567,f"Trial used less CPU in {count} of {len(differences)} repeats",25,DIM)
    d.line((65,648,1373,648),fill="#52646a",width=2)
    text(d,65,678,"The switch isolates the reader. The first two-notebook Linux result still determines selection.",27)
    return im


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("root","source","mac","ubuntu","live","paired","within","output"):p.add_argument(n,type=Path)
    a=p.parse_args();film=Replay(a.root,a.source)
    end=results(read(a.mac),read(a.ubuntu),read(a.live));paired=paired_results(read(a.paired))
    within=one_process(read(a.within))
    a.output.parent.mkdir(parents=True,exist_ok=True)
    cmd=["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),
         "-i","pipe:0","-c:v","libx264","-threads","3","-preset","veryfast","-crf","18","-pix_fmt","yuv420p","-movflags","+faststart",str(a.output)]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    for i in range(37*FPS):
        if i<14*FPS:im=film.example(i)
        elif i<23*FPS:im=end
        elif i<30*FPS:im=paired
        else:im=within
        proc.stdin.write(im.tobytes())
    proc.stdin.close()
    if proc.wait():raise RuntimeError("Video encoding failed")
    print("First six seconds",film.turns[0][:2],"example",film.sample[:2],"duration 37 seconds")

if __name__=="__main__":main()
