"""Show a live matched course continuously, with decisions from its original ledger."""
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from runpy import run_path
import json
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[4]
sys.path.insert(0,str(STUDY))
from audit import frames
font = run_path(str(STUDY.parent/"court-and-opening/film.py"))["font"]


def render(root,measurement,name,out,platform="Ubuntu"):
    data=json.loads(measurement.read_bytes())[name]
    change=data["first_different_action"]
    events=data["recognition"]["scorecard_requests"]
    regions={e["frame"]:e for e in events}
    if not change or not change["earlier_cameras_match"] or not events or events[0]["frame"]!=change["decision"]:
        raise ValueError("The first input must change on matching Game Over pictures")
    sets=[root/(name+"-"+role) for role in ("parent","revised")]
    pictures=[frames(d) for d in sets]
    last=max(pictures[0])
    if set(pictures[0])!=set(pictures[1]) or len(pictures[0])!=last:
        raise ValueError("Incomplete matched footage")
    @lru_cache(maxsize=12)
    def camera(i,tick):
        key=pictures[i][tick]
        raw=(sets[i]/"pictures"/(key+".jpg")).read_bytes()
        if sha256(raw).hexdigest()!=key:
            raise ValueError("The camera changed")
        with Image.open(BytesIO(raw)) as im:
            w,h=im.size
            field=im.convert("RGB")
            if i==1 and tick in regions:
                event=regions[tick]
                l,t,r,b=event["box"]
                vw,vh=event["view"]
                ImageDraw.Draw(field).rectangle((l*w/vw-3,t*h/vh-3,r*w/vw+3,b*h/vh+3),outline="#9ce8bc",width=3)
            court=field.crop((w//2-round(.34*h),0,w//2+round(.34*h),h))
            court.thumbnail((425,452),Image.Resampling.LANCZOS)
            return court.convert("RGB")
    def label(r,tick):
        for w in r["titles"]:
            if w["start"]<=tick<=w["end"]:
                return "Title screen"
        for i,l in enumerate(r["lives"],1):
            if l["start"]<=tick<=l["end"]:
                seen=[c["score"] for c in l["changes"] if c["frame"]<=tick]
                return f"Life {i}   ·   Score {seen[-1]}" if seen else f"Life {i}"
        return ""
    old,new=data["parent"],data["revised"]
    first=events[0]["frame"]
    second=new["lives"][1]
    point=next((row["frame"] for row in second["changes"] if row["score"]==1), None)
    title,label_font,body,small=font(32,True),font(23,True),font(20),font(16)
    holds={first:36,second["start"]:22,last:30}
    if point:holds[point]=24
    ticks=[t for t in range(1,last+1) for _ in range(holds.get(t,1))]
    out.parent.mkdir(parents=True,exist_ok=True)
    encoder=subprocess.Popen(["ffmpeg","-hide_banner","-loglevel","error","-n","-f","rawvideo","-pixel_format","rgb24",
        "-video_size","1080x680","-framerate","20","-i","-","-an","-c:v","libx264","-preset","fast","-crf","18",
        "-pix_fmt","yuv420p","-movflags","+faststart",str(out)],stdin=subprocess.PIPE)
    try:
        for t in ticks:
            panel=Image.new("RGB",(1080,680),"#111e26");draw=ImageDraw.Draw(panel)
            draw.text((30,20),"Reading Game Over while the sky keeps moving",font=title,fill="#f4f6f7")
            draw.text((1050,30),f"{t/20:.2f} s",anchor="ra",font=body,fill="#d5e2e6")
            for i,(row,caption,color) in enumerate(((old,"Previous notebook","#ebbc9d"),(new,"Reads the two words","#a7e3c1"))):
                x=30+i*520
                draw.line((x,72,x+496,72),fill=color,width=3)
                draw.text((x,84),caption,fill=color,font=label_font)
                draw.text((x+496,88),label(row,t),anchor="ra",font=small,fill="white")
                img=camera(i,t)
                panel.paste(img,(x+(496-img.width)//2,122))
            if t<first:
                line="Both notebooks have received identical pictures and sent the same controls."
            elif t<second["start"]:
                line=f"At {first/20:.2f} s, the revised notebook reads both words and presses Space."
            elif point and t>=point:
                line="The counter records points in a later life. Each life starts again at zero."
            else:
                line="The title has cleared. The revised notebook is playing another life."
            draw.text((30,588),line,font=body,fill="white")
            draw.text((30,632),f"Original {platform} cameras   /   Complete {round((last+4)/20)}-second course   /   Brief holds on recorded decisions",font=small,fill="#a9bdc7")
            encoder.stdin.write(panel.tobytes())
    finally:
        encoder.stdin.close()
        if encoder.wait():raise RuntimeError("Encoding failed")
    return dict(course=name,frames=len(ticks),fps=20,first_difference=first,second_life_first_point=point,
                bytes=out.stat().st_size,sha256=sha256(out.read_bytes()).hexdigest())


if __name__=="__main__":
    root,report,name,out,*platform=sys.argv[1:]
    print(json.dumps(render(Path(root),Path(report),name,Path(out),*platform),indent=2))
