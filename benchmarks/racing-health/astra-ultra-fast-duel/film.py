"""Render the two independent clocks and the actual input and call ledgers."""
import argparse
from bisect import bisect_right
from functools import lru_cache
from io import BytesIO
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont
from audit import Camera, read, short_command

W,H=1920,1080
FPS=20
INTRO, RACE, DETAIL, END = 5,60,8,9
DURATION=INTRO+RACE+2*DETAIL+END
BG="#09151b"; PANE="#112229"; INK="#f3f4e9"; MUTE="#b1c2bf"; RULE="#395052"
LIME="#c5f790"; IRIS="#c5baff"; GREEN="#74edaa"; ORANGE="#ffae57"; BLUE="#56b4ff"

def measured_ms(value):
    if value>=1000:return f"{value/1000:.2f} s"
    return f"{value:.1f} ms" if value>=1 else f"{value:.2f} ms"

class Film:
    def __init__(self,work,study,fonts):
        self.work,self.fonts=work,fonts
        self.camera={k:Camera(work/k) for k in ("sdcp","astra")}
        self.summary=read(study/"results.json")
        self.perception=read(work/"sdcp"/"perception.json")
        self.log={}
        self.hud={}
        for k in self.camera:
            rows=[x for x in read(study/"transcript.json") if x["driver"]==k and not x["shared_start"]]
            self.log[k]=rows
            self.hud[k]=read(work/k/"hud.json")
        self.focus=next((r for r in self.log["astra"] if r["receipt"].get("ok") and r["source"]>=24),self.log["astra"][0])
        self.focus_tick=self.focus["returned"]
        self.steer=next(r for r in self.log["sdcp"] if r["source"]>=24 and self.perception[str(r["source"])].get("car")
                        and r["receipt"].get("ok") and any(k in ("ArrowLeft","ArrowRight")
                        for s in r["command"]["arguments"].get("steps",[]) for k in s["keys"]))
        self.base=self.foundation()
        self.hero=None
        self.finish=None
        self.replay=None
        self.steering=None

    @lru_cache(maxsize=96)
    def font(self,size,face="regular"):
        name={"regular":"dm-sans.ttf","bold":"dm-sans-bold.ttf","label":"barlow-semibold.ttf"}[face]
        return ImageFont.truetype(str(self.fonts/name),size)

    def type(self,d,x,y,s,size,face="regular",color=INK,anchor="lt"):
        d.text((x,y),str(s),font=self.font(size,face),fill=color,anchor=anchor,stroke_width=0)

    def wrap(self,d,x,y,words,width,size,color=INK,face="regular",line_height=None):
        font=self.font(size,face);lines=[];line=""
        for word in words.split():
            both=(line+" "+word).strip()
            if line and d.textlength(both,font=font)>width:
                lines.append(line);line=word
            else:line=both
        if line:lines.append(line)
        for i,line in enumerate(lines):self.type(d,x,y+i*(line_height or size+5),line,size,face,color)
        return len(lines)

    def fitted(self,d,x,y,s,width,size,color=INK,face="regular",minimum=16):
        while size>minimum and d.textlength(s,font=self.font(size,face))>width:size-=1
        if d.textlength(s,font=self.font(size,face))>width:
            while s and d.textlength(s+"…",font=self.font(size,face))>width:s=s[:-1]
            s+="…"
        self.type(d,x,y,s,size,face,color)

    def label(self,d,x,y,s,color=MUTE,size=23):
        self.type(d,x,y,s,size,"label",color)

    def line(self,d,xy,fill=RULE,width=2):d.line(xy,fill=fill,width=width)

    @lru_cache(maxsize=48)
    def screen(self,arm,tick,size,board=False):
        with Image.open(BytesIO(self.camera[arm].jpeg(tick))) as im:
            if board:
                w,h=im.size;im=im.crop((w//10,h//10,w-w//10,h-h//10))
            return im.convert("RGB").resize((size,size),Image.Resampling.LANCZOS)

    @lru_cache(maxsize=96)
    def mask(self,source,size):
        path=self.work/"sdcp"/"observations"/self.perception[str(source)]["map"]
        with Image.open(path) as im:return im.convert("RGB").resize((size,size),Image.Resampling.NEAREST)

    def foundation(self):
        im=Image.new("RGB",(W,H),BG);d=ImageDraw.Draw(im)
        self.label(d,54,24,"OFF LINE     /     CONTEST PRACTICE",GREEN,23)
        self.type(d,52,53,"Inside the turn",58,"bold")
        self.type(d,1866,28,"SAME COURSE   /   TWO INDEPENDENT RUNS",23,"label",MUTE,"rt")
        self.line(d,(52,129,1868,129))
        self.line(d,(960,159,960,1001))
        for k,x,accent in (("sdcp",52,LIME),("astra",987,IRIS)):
            self.line(d,(x,159,x,211),accent,7)
            self.type(d,x+18,154,"SDCP" if k=="sdcp" else "GPT-6.3 Astra",48,"bold")
            self.label(d,x+19,216,"LOCAL RACING POLICY" if k=="sdcp" else "HOSTED VISION MODEL  /  ULTRA + FAST",accent,23)
            self.label(d,x,271,"LIVE ROAD")
            self.label(d,x+451,271,"STEERING MASK" if k=="sdcp" else "LAST JPEG SENT")
            self.line(d,(x,297,x+419,297),accent)
            self.line(d,(x+451,297,x+870,297),accent)
            d.rounded_rectangle((x,788,x+870,960),radius=12,fill=PANE)
        self.line(d,(52,1015,1868,1015))
        self.label(d,52,1034,"RECORDED AT 20 FRAMES / SECOND",MUTE,22)
        self.type(d,1866,1034,"THE ROAD KEEPS MOVING WHILE THE DRIVERS DECIDE",22,"label",MUTE,"rt")
        return im

    def row_at(self,arm,key,tick):
        rows=self.log[arm]
        if key=="returned":
            rows=[r for r in rows if not r["receipt"].get("missed_end")]
        i=bisect_right([r[key] for r in rows],tick)-1
        return rows[i] if i>=0 else None,i

    def track(self,tick):
        im=self.base.copy();d=ImageDraw.Draw(im)
        d.rectangle((52,126,52+int(1816*tick/1200),130),fill=GREEN)
        self.type(d,1865,60,f"{tick/20:05.2f}  /  60.00 s",45,"bold",INK,"rt")
        for arm,x,ac in (("sdcp",52,LIME),("astra",987,IRIS)):
            im.paste(self.screen(arm,tick,419,True),(x,308))
            sent,_=self.row_at(arm,"sent",tick); returned,idx=self.row_at(arm,"returned",tick)
            _,_,hud=self.hud[arm][tick-1]
            self.type(d,x+870,167,str(hud) if hud is not None else "—",52,"bold",ac,"rt")
            self.type(d,x+870,222,"SCREEN SCORE",20,"label",MUTE,"rt")
            active=self.camera[arm].rows[tick-1][-1]
            held=" + ".join(key.replace("Arrow","") for key in active) or "neutral"
            self.label(d,x,745,"APPLIED KEYS",MUTE,21)
            self.type(d,x+134,741,held,27,"bold")
            if sent:
                src=sent["source"]
                im.paste(self.mask(src,419) if arm=="sdcp" else self.screen(arm,src,419),(x+451,308))
                self.label(d,x+451,745,f"FRAME {src:04d}  /  {(tick-src)/20:.2f} s OLD",ac,23)
            else:
                d.rectangle((x+451,308,x+869,726),fill=PANE)
                self.label(d,x+477,490,"AWAITING FIRST DRIVING FRAME")
            self.label(d,x+20,803,"SDCP MEASUREMENTS" if arm=="sdcp" else "ASTRA’S PUBLIC CAPTION",ac,22)
            if returned:
                self.type(d,x+850,803,f"CALL {idx+1:03d}   /   FROM FRAME {returned['source']:04d}   /   BACK AT {returned['returned']/20:.2f} s",21,"label",MUTE,"rt")
                caption=returned["caption"]
                self.wrap(d,x+20,837,caption,828,29,INK,line_height=33)
                cmd=short_command(returned["command"])
                if arm=="astra":cmd="drive("+returned["model_tool"]["arguments"]["keys"]+")  →  "+cmd
                self.fitted(d,x+20,924,cmd,829,23,ac,"bold",19)
            else:
                self.type(d,x+20,847,"Waiting for the first driving call.",30)
            if arm=="sdcp":
                for offset,(color,name) in zip((0,173,360,556),((GREEN,"Stripe"),(ORANGE,"Obstacle"),(BLUE,"Pickup"),(INK,"Car center"))):
                    d.rectangle((x+offset,982,x+offset+14,996),fill=color)
                    self.label(d,x+offset+25,977,name,MUTE,22)
            else:
                pending=sent and (not returned or sent["source"]>returned["source"])
                if pending:
                    self.label(d,x,977,f"WAITING ON DRIVE   /   {(tick-sent['sent'])/20:.2f} s SINCE DISPATCH",IRIS,22)
                else:self.label(d,x,977,"INPUT PHOTO HOLDS UNTIL THE NEXT DISPATCH",MUTE,22)
        return im

    def opening(self):
        im=Image.new("RGB",(W,H),BG);d=ImageDraw.Draw(im)
        self.label(d,78,67,"OFF LINE   /   GENERALIST GAMING AGENT",GREEN,30)
        self.type(d,68,165,"Inside",143,"bold");self.type(d,67,300,"the turn.",143,"bold",LIME)
        self.wrap(d,78,539,"Two drivers. The same road. One minute to stay on the line.",792,54,line_height=68)
        self.line(d,(78,843,874,843))
        self.type(d,79,880,"SDCP",38,"bold",LIME)
        self.type(d,203,880,"vs.",35,"regular",MUTE)
        self.type(d,278,880,"GPT-6.3 Astra",38,"bold",IRIS)
        self.label(d,79,944,"LOCAL RACING POLICY    /    ULTRA + FAST VISION MODEL",MUTE,24)
        r=self.focus
        im.paste(self.screen("astra",r["source"],620,True),(1120,130))
        d.rectangle((1120,130,1739,749),outline=INK,width=2)
        row,_=self.row_at("sdcp","sent",min(100,r["source"]))
        if row:
            d.rectangle((961,479,1311,829),fill=BG)
            im.paste(self.mask(row["source"],328),(972,490))
            d.rectangle((970,488,1301,819),outline=LIME,width=3)
            self.label(d,975,846,"SDCP’S PIXEL MASK",LIME,24)
        self.label(d,1370,772,"ASTRA’S ROAD PHOTO · DETAIL",IRIS,23)
        return im

    def closeup(self):
        r=self.focus
        im=Image.new("RGB",(W,H),BG);d=ImageDraw.Draw(im)
        self.label(d,72,42,"REPLAY   /   ONE RETURNED ASTRA CALL",IRIS,29)
        self.type(d,66,100,"The road moved.",88,"bold")
        self.type(d,1844,130,f"{(r['returned']-r['source'])/20:.2f} seconds",50,"bold",IRIS,"rt")
        self.label(d,75,255,"PICTURE ASTRA RECEIVED",IRIS)
        self.label(d,615,255,"ROAD WHEN THE CALL RETURNED",MUTE)
        im.paste(self.screen("astra",r["source"],490,True),(75,296))
        im.paste(self.screen("astra",r["returned"],490,True),(615,296))
        self.type(d,75,819,f"{r['source']/20:.2f} s  /  frame {r['source']}",28,"bold",IRIS)
        self.type(d,615,819,f"{r['returned']/20:.2f} s  /  frame {r['returned']}",28,"bold")
        self.label(d,1183,295,"ASTRA’S PUBLIC CAPTION",IRIS)
        self.wrap(d,1177,348,"“"+r["caption"]+"”",652,48,line_height=60)
        self.label(d,1183,650,"ACTUAL TOOL CALL",MUTE)
        self.fitted(d,1180,695,"drive("+r["model_tool"]["arguments"]["keys"]+")",650,45,IRIS,"bold")
        self.line(d,(74,909,1847,909))
        self.type(d,76,946,"Both crops come from the recorded camera. The gap includes the age of the photo at dispatch.",31)
        return im

    def steering_example(self):
        r=self.steer;f=r["source"];start=r["receipt"]["frame"]
        im=Image.new("RGB",(W,H),BG);d=ImageDraw.Draw(im)
        self.label(d,72,42,"REPLAY   /   ONE SDCP STEERING COMMAND",LIME,29)
        self.type(d,66,100,"Four frames at the wheel.",82,"bold")
        self.type(d,1848,130,"0.20 seconds",48,"bold",LIME,"rt")
        self.label(d,75,251,"ROAD AT THE DECISION",MUTE)
        self.label(d,614,251,"MEASUREMENTS USED TO STEER",LIME)
        im.paste(self.screen("sdcp",f,490,True),(75,293))
        im.paste(self.mask(f,490),(614,293))
        self.label(d,1180,251,"KEY ACTUALLY HELD",LIME)
        for i in range(4):
            n=start+i+1;keys=self.camera["sdcp"].rows[n-1][-1]
            y=309+107*i
            self.line(d,(1180,y+78,1848,y+78))
            self.label(d,1181,y+11,f"FRAME {n:04d}",MUTE,25)
            text=" + ".join(k.removeprefix("Arrow") for k in keys) or "Neutral"
            self.type(d,1845,y,text,44,"bold",LIME if keys else MUTE,"rt")
        self.type(d,75,819,f"{f/20:.2f} s  /  frame {f}",28,"bold")
        self.type(d,614,819,"Stripe, obstacles, pickups and car",27,"bold",LIME)
        self.line(d,(75,906,1848,906))
        self.label(d,76,956,"ACTUAL COMMAND",MUTE,24)
        self.fitted(d,314,941,short_command(r["command"]),1530,46,LIME,"bold")
        return im

    def outcome(self):
        im=Image.new("RGB",(W,H),BG);d=ImageDraw.Draw(im)
        self.label(d,72,48,"RESULTS   /   ONE 60-SECOND PRACTICE COURSE",GREEN,30)
        self.type(d,65,106,"At the finish",90,"bold")
        self.line(d,(73,239,1847,239))
        for arm,x,color,name in (("sdcp",74,LIME,"SDCP"),("astra",994,IRIS,"GPT-6.3 Astra")):
            result=self.summary[arm]
            self.type(d,x,285,name,48,"bold",color)
            self.type(d,x-6,378,str(result["best"]),151,"bold")
            self.label(d,x,550,"BEST VERIFIED SCORE",MUTE,26)
            im.paste(self.screen(arm,result["peak_frame"],236,True),(x+555,359))
            self.label(d,x+555,611,"SCORE ON CAMERA",MUTE,21)
            self.line(d,(x,679,x+816,679))
            self.type(d,x,718,measured_ms(result["median_ms"]),65,"bold",color)
            self.type(d,x,807,"median time to return a command",31)
            self.type(d,x,880,f"{result['applied']} of {result['calls']} driving calls applied",33,"bold")
        self.line(d,(72,961,1848,961))
        self.label(d,74,996,"LOCAL GAME POLICY VS. HOSTED GENERAL MODEL  /  HOSTED TIMING INCLUDES TRANSPORT AND CAPTION GENERATION",MUTE,25)
        return im

    def frame(self,index):
        if index<INTRO*FPS:
            if self.hero is None:self.hero=self.opening()
            return self.hero
        index-=INTRO*FPS
        if index<RACE*FPS:return self.track(index+1)
        index-=RACE*FPS
        if index<DETAIL*FPS:
            if self.steering is None:self.steering=self.steering_example()
            return self.steering
        index-=DETAIL*FPS
        if index<DETAIL*FPS:
            if self.replay is None:self.replay=self.closeup()
            return self.replay
        if self.finish is None:self.finish=self.outcome()
        return self.finish

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("work","study","fonts","out"):p.add_argument(n,type=Path)
    p.add_argument("--stills",action="store_true");a=p.parse_args()
    film=Film(a.work,a.study,a.fonts)
    a.out.mkdir(parents=True,exist_ok=True)
    if a.stills:
        for sec in [0,9,25,48,66,76,84]:
            film.frame(sec*FPS).resize((960,540),Image.Resampling.LANCZOS).save(a.out/f"check-{sec}.jpg")
        return
    cmd=["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pixel_format","rgb24",
         "-video_size",f"{W}x{H}","-framerate",str(FPS),"-i","pipe:0","-i",str(a.work/"narration.m4a"),
         "-map","0:v:0","-map","1:a:0","-c:v","libx264","-preset","veryfast","-threads","4","-crf","18",
         "-pix_fmt","yuv420p","-c:a","copy","-movflags","+faststart",str(a.out/"inside-the-turn.mp4")]
    process=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        for i in range(DURATION*FPS):
            process.stdin.write(film.frame(i).tobytes())
    finally:
        process.stdin.close()
    if process.wait():raise RuntimeError("Video encoder failed")

if __name__=="__main__":main()
