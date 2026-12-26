"""Show one complete practice seed with the original pictures and the physical turns requested."""
from argparse import ArgumentParser
from bisect import bisect_right
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess

from PIL import Image, ImageDraw
from play import BENCH, DIRECTIONS, LAYOUTS, read, save

font = run_path(str(BENCH/"crate-pushing/movie.py"))["label_font"]
PANELS = (("table","selected","Previous player"),("table","candidate","New player"),("sentences","candidate","New player"))
INK, MUTED, BG = "#182f32", "#475d5d", "#f6f3e9"

@lru_cache(maxsize=120)
def field(path):
    assert sha256(path.read_bytes()).hexdigest()==path.stem
    with Image.open(path) as image:
        x, y=(image.width-406)//2,(image.height-406)//2
        return image.convert("RGB").crop((x,y,x+406,y+406)).resize((338,338),Image.Resampling.LANCZOS)

def take(folder, layout, measured):
    packets=read(folder/"pictures.json")
    frames={round(t*20):folder/"pictures"/(digest+".jpg") for p in packets for t,digest in p["recent"]}
    rows=[json.loads(line) for line in (folder/"turns.jsonl").read_bytes().splitlines()]
    keys, _=LAYOUTS[layout]
    calls=[]
    for row in rows:
        if row["tool"]=="press_key":
            calls.append((row["frame"],row["params"]["key"]))
        elif row["tool"]=="sequence":
            seq=[k for step in row["params"].get("steps",[]) for k in step.get("keys",[])]
            if seq:
                calls.append((row["frame"],"+".join(seq)))
    labels={}
    for when,k in calls:
        if k in keys:
            labels[when]=k.upper()+"  /  "+DIRECTIONS[keys.index(k)]
        else:
            labels[when]=k
    return frames,labels,[p["confirmed_frame"] for p in measured["events"]]

def render(root, report, out, receipt):
    results=read(report)["wide"]["games"]
    panels=[]
    for layout,role,name in PANELS:
        label=layout+"-"+role
        panels.append(take(root/("wide-"+label)/"game",layout,results[label]))
    shared=set.intersection(*(set(item[0]) for item in panels))
    assert shared and len({panel[0][min(shared)].stem for panel in panels})==1
    first_press=min(panels[1][1])
    last=max(shared)
    # Play the opening at normal speed, then show every third capture on the original clock.
    timeline=[min(shared)]*25 + sorted(t for t in shared if t<=60) + sorted(t for t in shared if t>60 and t%3==0) + [last]*42
    out.parent.mkdir(parents=True,exist_ok=True)
    cmd=["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pixel_format","rgb24",
         "-video_size","1120x650","-framerate","20","-i","-","-an","-c:v","libx264","-crf","18",
         "-preset","veryfast","-pix_fmt","yuv420p","-movflags","+faststart",str(out)]
    title,head,body,small=font(40,True),font(24,True),font(21),font(17)
    count=0
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for t in timeline:
            im=Image.new("RGB",(1120,650),BG)
            d=ImageDraw.Draw(im)
            d.text((23,15),"Same snake. Different keys.",font=title,fill=INK)
            d.text((24,72),"Down is J in the first two games. In the third, the instructions say K.",font=body,fill=MUTED)
            for i,((layout,role,name),(frames,keys,food)) in enumerate(zip(PANELS,panels,strict=True)):
                x=24+i*365
                d.text((x,118),name,font=head,fill=INK)
                d.text((x,153),"Down = "+LAYOUTS[layout][0][1].upper(),font=body,fill=MUTED)
                im.paste(field(frames[t]),(x,192))
                d.text((x,544),f"Food collected   {bisect_right(food,t)}",font=head,fill=INK)
                last_key=next((keys[k] for k in reversed(keys) if k<=t),None)
                d.text((x,584),"Last key requested   "+(last_key or "none"),font=small,fill=MUTED)
            d.text((24,622),f"Game clock   {t/20:.2f} s",font=small,fill=MUTED)
            repeat=19 if t==first_press else 1
            data=im.tobytes()
            for _ in range(repeat):
                proc.stdin.write(data)
            count+=repeat
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Could not encode the practice recording")
    save(receipt,dict(sha256=sha256(out.read_bytes()).hexdigest(),frames=count,fps=20,
                      first_turn_frame=first_press,final_camera_frame=last,seed=results["arrows-selected"]["seed"],
                      cameras=[f"wide-{layout}-{role}" for layout,role,_ in PANELS]))

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for name in ("root","report","output","receipt"):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    render(a.root,a.report,a.output,a.receipt)
