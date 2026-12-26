"""Show the two complete May 21 flights, with their real inputs and pictured counters."""
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from runpy import run_path
import json,subprocess,sys

from PIL import Image,ImageDraw
from native import HERE,STUDY,load
sys.path.insert(0,str(STUDY))
from audit import frames

font=run_path(str(STUDY.parent/"court-and-opening/film.py"))["font"]


def film(root,dest,measurement=None):
    result=load(measurement or HERE/"mac-results.json")["may21"]
    roles=("parent","revised")
    if any(not result[role]["complete"] for role in roles) or result["first_different_action"]["decision"]!=24:
        raise ValueError("Unexpected May 21 camera")
    folders=[root/("may21-"+role) for role in roles]
    pictures=[frames(folder) for folder in folders]
    turns=[[json.loads(s) for s in (folder/"turns.jsonl").read_text().splitlines()] for folder in folders]
    if any(sorted(x)!=list(range(1,597)) for x in pictures):
        raise ValueError("Incomplete footage")
    @lru_cache(maxsize=16)
    def jpg(i,key):
        raw=(folders[i]/"pictures"/(key+".jpg")).read_bytes()
        if sha256(raw).hexdigest()!=key:raise ValueError("Modified camera")
        return Image.open(BytesIO(raw)).convert("RGB")
    dest.parent.mkdir(parents=True,exist_ok=True)
    encoder=subprocess.Popen(["ffmpeg","-hide_banner","-loglevel","error","-n","-f","rawvideo","-pixel_format",
        "rgb24","-video_size","1120x744","-framerate","20","-i","-","-an","-c:v","libx264",
        "-preset","fast","-crf","18","-pix_fmt","yuv420p","-movflags","+faststart",str(dest)],stdin=subprocess.PIPE)
    title,label,body,small=font(32,True),font(23,True),font(20),font(16)
    ticks=[t for t in range(1,597) for _ in range({12:28,24:30,146:21,596:21}.get(t,1))]
    try:
        for t in ticks:
            out=Image.new("RGB",(1120,744),"#111c26");d=ImageDraw.Draw(out)
            d.text((33,20),"The bird was in the right place",fill="white",font=title)
            d.text((1086,30),f"{t/20:.2f} s",anchor="ra",font=body,fill="#d9e3e8")
            for i,(role,name,color) in enumerate(zip(roles,("First-flap player","Checks both earlier sightings"),("#eeb69e","#9ee6bf"))):
                x=34+543*i
                d.line((x,77,x+508,77),fill=color,width=3)
                d.text((x,89),name,font=label,fill=color)
                points=[v["score"] for v in result[role]["changes"] if v["frame"]<=t]
                if points:d.text((x+505,94),f"Gates  {points[-1]}",font=body,fill="white",anchor="ra")
                im=jpg(i,pictures[i][t]);w,h=im.size
                court=im.crop((w//2-220,20,w//2+220,h-55))
                court.thumbnail((434,478),Image.Resampling.LANCZOS)
                out.paste(court,(x+(508-court.width)//2,134))
                sent=next((v for v in reversed(turns[i]) if v["frame"]<=t and v["tool"]!="skip"),None)
                if sent:d.text((x,625),f"Last input   {sent['seconds']:.2f} s",font=small,fill=color)
            text=("Both players saw the same bird before and after the start key." if t<12 else
                  "The outline reader loses the bird here. It already has two matching sightings." if t<24 else
                  "At 1.20 s the first player queued a flap. The new player waited." if t<100 else
                  "The second gap is higher than the first." if t<146 else
                  "Watch the score drawn by each game as the flights separate.")
            d.text((33,664),text,font=body,fill="white")
            d.text((33,708),"May 21 practice course   /   Original organizer cameras   /   Holds at three decisions and the finish",
                   font=small,fill="#a8bbc7")
            encoder.stdin.write(out.tobytes())
    finally:
        encoder.stdin.close()
        if encoder.wait():raise RuntimeError("Encoding failed")
    return dict(frames=len(ticks),fps=20,sha256=sha256(dest.read_bytes()).hexdigest(),bytes=dest.stat().st_size)


if __name__=="__main__":
    print(json.dumps(film(*map(Path,sys.argv[1:])),indent=2))
