"""Make the complete April 19 comparison from the two original participant cameras."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys

from PIL import Image,ImageDraw

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from audit import frames
font=run_path(str(HERE.parents[1]/"court-and-opening/film.py"))["font"]


def render(root,output):
    paths=[root/"april19-selected",root/"april19-shared-start"]
    camera=[frames(p) for p in paths]
    turns=[[json.loads(r) for r in (p/"turns.jsonl").read_text().splitlines()] for p in paths]
    if (any(sorted(t)!=list(range(1,597)) for t in camera) or camera[0][1]!=camera[1][1]
            or any(t["tool"]!="skip" for t in turns[0]) or turns[1][0]["params"]!={"key":"Space"}):
        raise ValueError("Unexpected camera or opening inputs")
    output.parent.mkdir(parents=True,exist_ok=True)
    encoder=subprocess.Popen(["ffmpeg","-hide_banner","-loglevel","error","-n","-f","rawvideo",
        "-pixel_format","rgb24","-video_size","1120x724","-framerate","20","-i","-",
        "-an","-c:v","libx264","-preset","fast","-crf","18","-pix_fmt","yuv420p","-movflags","+faststart",
        str(output)],stdin=subprocess.PIPE)
    title,label,body,small=font(34,True),font(23,True),font(20),font(16)
    ticks=[*range(1,597),*[596]*20]
    try:
        for tick in ticks:
            sheet=Image.new("RGB",(1120,724),"#101822")
            draw=ImageDraw.Draw(sheet)
            draw.text((34,17),"The same instruction, two starts",font=title,fill="white")
            draw.text((976,29),f"{tick/20:.2f} s",font=body,fill="#cfd9e4")
            for i,(path,table) in enumerate(zip(paths,camera)):
                x=(36,581)[i]
                color=("#b7c6d8","#6ddcca")[i]
                draw.line((x,77,x+506,77),fill=color,width=3)
                draw.text((x,88),("Selected notebook","Reads the documented start key")[i],font=label,fill=color)
                key=table[tick]
                raw=(path/"pictures"/(key+".jpg")).read_bytes()
                if sha256(raw).hexdigest()!=key:raise ValueError("Corrupt camera")
                src=Image.open(BytesIO(raw))
                if src.size!=(900,700):raise ValueError("Unexpected April 19 viewport")
                court=src.crop((242,21,658,643))
                court.thumbnail((420,473),Image.Resampling.LANCZOS)
                sheet.paste(court,(x+(506-court.width)//2,126))
            caption=("Both receive the same picture and the same written controls." if tick<4 else
                     "The revised player pressed Space on its first decision, at 0.20 seconds." if tick<114 else
                     "The released player is still waiting. The score is printed above the flying bird." if tick<564 else
                     "The tenth gate scores at 28.20 seconds. Both notebooks answered all 149 turns.")
            draw.text((34,626),caption,font=body,fill="white")
            draw.text((34,676),"April 19 practice course  /  Both original cameras  /  Normal game speed",font=small,fill="#a6b7c8")
            encoder.stdin.write(sheet.tobytes())
    finally:
        encoder.stdin.close()
        if encoder.wait(): raise RuntimeError("Video encoding failed")
    return {"frames":len(ticks),"fps":20,"sha256":sha256(output.read_bytes()).hexdigest(),"bytes":output.stat().st_size}


if __name__=="__main__":
    print(json.dumps(render(*map(Path,sys.argv[1:])),indent=2))
