"""Play both original cameras to the same photographed point and hold each arrival."""
from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

def frames(run):
    return {round(t*20):digest for packet in json.loads((run/"pictures.json").read_bytes()) for t,digest in packet["recent"]}

def render(left, right, result, output, typeface):
    candidates=[x for x in result["matched_pictures"] if x["step"]>=3 and x["seconds_saved"]>=1.]
    target=max(candidates,key=lambda x:(x["seconds_saved"],x["step"]))
    finish=[round(target[key]*20) for key in ("earlier_seconds","revised_seconds")]
    start=max(2,min(finish)-175)
    # Preserve a common clock and show the unmodified pictures either side of each arrival.
    timeline=range(start,max(finish)+35,2)
    history=[frames(left),frames(right)]
    fonts=[ImageFont.truetype(str(typeface),s) for s in (29,22,17)]
    with subprocess.Popen(["ffmpeg","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1120x710","-r","20",
                           "-i","-","-an","-c:v","libx264","-crf","19","-threads","2","-pix_fmt","yuv420p","-movflags","+faststart",output],
                          stdin=subprocess.PIPE) as ff:
        for tick in timeline:
            canvas=Image.new("RGB",(1120,710),"#102126");draw=ImageDraw.Draw(canvas)
            draw.text((20,15),"The same junction, reached two ways",font=fonts[0],fill="white")
            draw.text((1100,20),f"Game {tick/20:.1f} s  ·  2× speed",font=fonts[1],fill="white",anchor="rt")
            for i,run in enumerate((left,right)):
                x=20+550*i;shown=min(tick,finish[i]);done=tick>=finish[i]
                draw.text((x,63),("Turns to check each side","Remembers walls seen ahead")[i],font=fonts[1],fill="#a5e3d6")
                key=history[i].get(shown)
                if key:
                    with Image.open(run/"pictures"/(key+".jpg")) as raw:
                        img=raw.crop((200,80,800,680)).resize((530,530),Image.Resampling.LANCZOS)
                    canvas.paste(img,(x,100))
                else:draw.text((x+25,340),"No picture delivered",font=fonts[1],fill="white")
                note=f"Arrival frame held  ·  {finish[i]/20:.1f} s" if done else "Original game camera"
                draw.text((x,650),note,font=fonts[1],fill="white")
            ff.stdin.write(canvas.tobytes())
        ff.stdin.close()
        if ff.wait():raise RuntimeError("ffmpeg failed")
    return target

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for arg in ("earlier","revised","matched","output","font"):p.add_argument(arg,type=Path)
    a=p.parse_args()
    print(json.dumps(render(a.earlier,a.revised,json.loads(a.matched.read_bytes()),a.output,a.font),indent=2))
