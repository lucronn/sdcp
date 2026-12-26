"""Show the first diverging flap decisions on the two original camera streams."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys

from PIL import Image,ImageDraw
from verify import first_difference

HERE=Path(__file__).resolve().parent
font=run_path(str(HERE.parent/"film.py"))["font"]


def render(before,after,path):
    folders=(before,after)
    movies=[{round(t*20):key for row in json.loads((folder/"pictures.json").read_bytes())
             for t,key in row["recent"]} for folder in folders]
    if any(sorted(m)!=list(range(1,597)) for m in movies):
        raise ValueError("The paired cameras must be continuous")
    split=first_difference(before,after)
    tick=split["frame"]
    if not (split["same_picture"] and split["previous_delay"]==1 and split["trial_delay"]==2):
        raise ValueError("The recorded first difference is not a one-frame delayed flap")
    # Two seconds to inspect the actual common frame where the commands diverge.
    timeline=list(range(1,tick))+[tick]*41+list(range(tick+1,597))
    path.parent.mkdir(parents=True,exist_ok=True)
    cmd=["ffmpeg","-hide_banner","-loglevel","error","-n","-f","rawvideo","-pixel_format","rgb24",
         "-video_size","1200x752","-framerate","20","-i","-","-c:v","libx264","-preset","fast",
         "-pix_fmt","yuv420p","-crf","20","-movflags","+faststart",str(path)]
    encoder=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    heading,label,fine=font(31,True),font(23,True),font(19)
    colors=("#cadeec","#a9e8c8")
    for frame in timeline:
        sheet=Image.new("RGB",(1200,752),"#112431")
        draw=ImageDraw.Draw(sheet)
        draw.text((32,20),"Choosing when to flap",fill="white",font=heading)
        clock="Frozen decision picture" if frame==tick else "Game clock"
        draw.text((1168,29),f"{clock}   /   {frame/20:.2f} s",fill="#c0d0d8",font=fine,anchor="ra")
        draw.line((32,69,1168,69),fill="#40616e")
        for i,folder in enumerate(folders):
            x=31+i*601
            draw.text((x,87),("Previous flight player","Flight player measuring its rise")[i],fill=colors[i],font=label)
            jpg=(folder/"pictures"/(movies[i][frame]+".jpg")).read_bytes()
            if sha256(jpg).hexdigest()!=movies[i][frame]:raise ValueError("Corrupt camera")
            from io import BytesIO
            with Image.open(BytesIO(jpg)) as im:
                w,h=im.size
                # The game places its scoreboard at the top of the viewport.
                area=im.crop(((w-440)//2,0,(w+440)//2,h))
                area.thumbnail((500,541),Image.Resampling.LANCZOS)
                sheet.paste(area,(x+(538-area.width)//2,127))
            if frame==tick:
                text=("Flap queued after 1 frame","Flap queued after 2 frames")[i]
            elif frame>tick:
                text=("Original camera after the earlier flap","Original camera after the later flap")[i]
            else:
                text="Same game and controls"
            draw.text((x,693),text,fill=colors[i],font=fine)
        draw.line((599,86,599,716),fill="#40616e")
        encoder.stdin.write(sheet.tobytes())
    encoder.stdin.close()
    if encoder.wait():raise RuntimeError("Video encoder failed")
    return {"frames":len(timeline),"fps":20,"camera_frames":596,"held_frame":tick,
            "sha256":sha256(path.read_bytes()).hexdigest(),"bytes":path.stat().st_size}


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for key in ("before","after","video"):cli.add_argument(key,type=Path)
    args=cli.parse_args()
    print(json.dumps(render(args.before,args.after,args.video),indent=2))
