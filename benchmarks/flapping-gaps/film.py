"""Render the original paired organizer camera streams on the same episode clock."""
from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont


def font(size,bold=False):
    names=("/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Arial.ttf",
           "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    return ImageFont.truetype(next(p for p in names if Path(p).exists()),size)


def film(before,after,out):
    folders=[before,after]
    frames=[{round(t*20):key for row in json.loads((p/"pictures.json").read_bytes())
             for t,key in row["recent"]} for p in folders]
    actions=[{r["frame"]:r for r in map(json.loads,(p/"turns.jsonl").read_text().splitlines())} for p in folders]
    timeline=sorted(set(frames[0]) & set(frames[1]))
    if timeline!=list(range(1,max(timeline)+1)):
        raise ValueError("Paired cameras have a discontinuity")
    out.parent.mkdir(parents=True,exist_ok=True)
    command=["ffmpeg","-hide_banner","-loglevel","error","-n","-f","rawvideo","-pixel_format","rgb24",
             "-video_size","1120x730","-framerate","20","-i","-","-c:v","libx264","-preset","fast",
             "-crf","21","-pix_fmt","yuv420p","-movflags","+faststart",str(out)]
    proc=subprocess.Popen(command,stdin=subprocess.PIPE)
    title,label,small=font(33,True),font(24,True),font(18)
    for frame in timeline:
        canvas=Image.new("RGB",(1120,730),"#15242e")
        draw=ImageDraw.Draw(canvas)
        draw.text((34,20),"Timing the flap",font=title,fill="white")
        draw.text((1086,30),f"{frame/20:04.1f} s  /  30 s",anchor="ra",font=small,fill="#bbcdcf")
        for i,folder in enumerate(folders):
            x=34+i*545
            labeltext=("Previous notebook","Camera-guided flaps")[i]
            draw.text((x,81),labeltext,font=label,fill=("#cbd3dc","#a2e5c8")[i])
            with Image.open(folder/"pictures"/(frames[i][frame]+".jpg")) as picture:
                w,h=picture.size
                # Center crop retains the whole 400x600 court on both viewports.
                court=picture.crop(((w-420)//2,(h-600)//2,(w+420)//2,(h+600)//2))
                court.thumbnail((402,540))
                canvas.paste(court,(x+(506-court.width)//2,125))
            turn=actions[i].get(frame//4*4,{})
            params=turn.get("params",{})
            if turn.get("tool")=="sequence":
                key=next((step["keys"][0] for step in params.get("steps",[]) if step.get("keys")),None)
            else:
                key=params.get("key")
            control={"Space":"Flap","r":"Restart"}.get(key,"Observe")
            draw.text((x,672),control,font=small,fill="#e1e7e9")
        draw.line((560,80,560,687),fill="#52646b")
        proc.stdin.write(canvas.tobytes())
    proc.stdin.close()
    if proc.wait():
        raise RuntimeError("Video encoding failed")
    return {"first_frame":timeline[0],"last_frame":timeline[-1],"fps":20,"seconds":len(timeline)/20}

if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    for key in ("before","after","out"):parser.add_argument(key,type=Path)
    print(json.dumps(film(**vars(parser.parse_args()))))
