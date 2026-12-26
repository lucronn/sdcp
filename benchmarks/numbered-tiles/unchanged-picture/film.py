"""Render the actual decision pictures and cumulative measured thumbnail decodes."""
import argparse
from bisect import bisect_right
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from PIL import Image, ImageDraw, ImageFont

def font(size,bold=False):
    options=(Path("/System/Library/Fonts/Supplemental")/("Arial Bold.ttf" if bold else "Arial.ttf"),
             Path("/usr/share/fonts/truetype/dejavu")/("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"))
    return ImageFont.truetype(str(next(p for p in options if p.is_file())),size)

def render(game,report,dest):
    rows=list(map(json.loads,(game/"turns.jsonl").read_bytes().splitlines()))
    assert len(rows)==449
    images=[r["image_sha256"] for r in rows]
    tally=[]
    for i,key in enumerate(images):
        tally.append((tally[-1] if tally else 0)+int(i==0 or key!=images[i-1]))
    assert tally[-1]==sum(p["decodes"] for p in report["counts"]["trial"]["phases"].values())
    decoded=report["counts"]["selected"]["phases"]
    assert len(rows)==sum(p["decodes"] for p in decoded.values())
    # Real-time excerpts around the opening and the finish, then the remaining clock at 10x speed.
    cut=[(n,"Real time") for n in range(4,90)]+[(n,"Real time") for n in range(381,484)]
    cut += [(n,"10× speed") for n in range(484,1797,10)]
    cut += [(1796,"Final count")]*55
    title,sub,label,big,body=[font(44,True),font(29),font(25),font(62,True),font(21)]
    dest.parent.mkdir(parents=True,exist_ok=True)
    command=["ffmpeg","-v","error","-y","-f","rawvideo","-pixel_format","rgb24","-video_size","1280x720","-framerate","20","-i","-",
             "-c:v","libx264","-crf","19","-preset","fast","-pix_fmt","yuv420p","-movflags","+faststart",str(dest)]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as encoder:
        for tick,note in cut:
            idx=tick//4-1
            key=images[idx]
            frame=Image.new("RGB",(1280,720),"#14282b")
            draw=ImageDraw.Draw(frame)
            draw.text((45,28),"Reading the same puzzle twice",font=title,fill="white")
            draw.text((47,99),"Numbered puzzle  /  Original contest practice recording",font=sub,fill="#b5daca")
            draw.rectangle((47,171,585,618),fill="white")
            with Image.open(game/"pictures"/(key+".jpg")) as img:
                panel=img.crop((282,149,558,442)).resize((404,429),Image.Resampling.NEAREST)
                frame.paste(panel,(114,178))
            draw.text((640,172),"Game clock",font=label,fill="#bed7cf")
            draw.text((640,210),f"{tick/20:.1f} s",font=big,fill="white")
            draw.text((1236,224),note,font=label,fill="#c3d7dc",anchor="ra")
            draw.text((640,321),"Times the camera image was decoded",font=label,fill="white")
            for top,name,value,color in ((383,"Previous notebook",idx+1,"#ccd2d1"),(495,"Revised notebook",tally[idx],"#acdfc1")):
                draw.text((640,top),name,font=label,fill=color)
                draw.text((1218,top-9),str(value),font=font(42,True),fill=color,anchor="ra")
                draw.rectangle((640,top+54,1218,top+63),fill="#2b4548")
                draw.rectangle((640,top+54,640+round(578*value/len(rows)),top+63),fill=color)
            draw.text((47,657),"Both notebooks made the same decision on every turn.",font=body,fill="#d7e5e2")
            encoder.stdin.write(frame.tobytes())
        encoder.stdin.close()
        if encoder.wait(): raise RuntimeError("Could not encode the replay")
    return {"sha256":sha256(dest.read_bytes()).hexdigest(),"width":1280,"height":720,"frames":len(cut),"seconds":len(cut)/20,
            "path":"media/practice-demos/numbered-picture-reuse/puzzle-decodes.mp4"}

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("game","report","dest"): cli.add_argument(name,type=Path)
    opt=cli.parse_args()
    print(json.dumps(render(opt.game,json.loads(opt.report.read_bytes()),opt.dest),indent=2))
