"""Show the three development flights on the same game clock."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys

from PIL import Image, ImageDraw
from audit import frames

HERE=Path(__file__).resolve().parent
font=run_path(str(HERE.parent/"court-and-opening/film.py"))["font"]


def render(root, out):
    folders=[root/name for name in ("start-baseline","gravity-pilot","april1-candidate")]
    timelines=[frames(p) for p in folders]
    if any(sorted(t)!=list(range(1,597)) for t in timelines):
        raise ValueError("Each film needs 596 original pictures")
    if not (timelines[0][168]==timelines[1][168]==timelines[2][168] and timelines[1][316]==timelines[2][316]):
        raise ValueError("Comparison no longer starts from the same picture")
    clock=[*range(120,168),*[168]*35,*range(169,316),*[316]*35,*range(317,481),*[480]*36]
    out.parent.mkdir(parents=True,exist_ok=True)
    encoder=subprocess.Popen(["ffmpeg","-hide_banner","-loglevel","error","-n","-f","rawvideo","-pix_fmt","rgb24",
        "-s","1140x720","-r","20","-i","-","-an","-c:v","libx264","-preset","fast","-crf","18",
        "-pix_fmt","yuv420p","-movflags","+faststart",str(out)],stdin=subprocess.PIPE)
    title,label,normal,small=font(33,True),font(21,True),font(20),font(16)
    names=("Selected notebook","Measured fall","Measured fall + color")
    colors=("#bcc8d4","#f2c568","#6cd9cc")
    last=None
    try:
        for tick in clock:
            if tick!=last:
                sheet=Image.new("RGB",(1140,720),"#101822")
                draw=ImageDraw.Draw(sheet)
                draw.text((28,18),"One course, three ways to fly it",font=title,fill="white")
                draw.text((992,31),f"{tick/20:05.2f} s",font=normal,fill="#ced9e3")
                for i,(folder,times) in enumerate(zip(folders,timelines)):
                    x=28+i*370
                    draw.line((x,78,x+345,78),fill=colors[i],width=3)
                    draw.text((x,90),names[i],font=label,fill=colors[i])
                    key=times[tick]
                    raw=(folder/"pictures"/(key+".jpg")).read_bytes()
                    if sha256(raw).hexdigest()!=key:
                        raise ValueError("Changed camera image")
                    camera=Image.open(BytesIO(raw))
                    if camera.size != (800,600): raise ValueError("Unexpected development viewport")
                    court=camera.crop((222,23,578,548))
                    court.thumbnail((345,472),Image.Resampling.LANCZOS)
                    sheet.paste(court,(x+(345-court.width)//2,127))
                if tick<168:
                    caption="All three get the same Space key and the same opening."
                elif tick<236:
                    caption="At 8.40 s the measured fall moves the next flap 100 ms earlier."
                elif tick<316:
                    caption="The first pipe ends the selected player's run. The other two score."
                elif tick<339:
                    caption="At 15.80 s a cloud touches the bird. Only the third player follows its yellow body."
                else:
                    caption="The three result cards read 0, 2 and 5."
                    if tick<460:
                        caption="The third player clears the cloud and keeps flying. Watch its counter."
                draw.text((28,624),caption,font=normal,fill="#ffffff")
                draw.text((28,673),"Original organizer cameras  /  April 1 practice course  /  20 frames per game second",font=small,fill="#a5b5c5")
                raw_frame=sheet.tobytes()
                last=tick
            encoder.stdin.write(raw_frame)
    finally:
        encoder.stdin.close()
        if encoder.wait(): raise RuntimeError("Video encoding failed")
    return dict(frames=len(clock),fps=20,bytes=out.stat().st_size,sha256=sha256(out.read_bytes()).hexdigest())


if __name__=="__main__":
    print(json.dumps(render(*map(Path,sys.argv[1:])),indent=2))
