"""Play both original cameras on their common 20 Hz organizer clock."""
from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess
from PIL import Image, ImageDraw, ImageFont

def font(size,bold=False):
    paths=[Path("/System/Library/Fonts/Supplemental")/("Arial Bold.ttf" if bold else "Arial.ttf"),
           Path("/usr/share/fonts/truetype/dejavu")/("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")]
    return ImageFont.truetype(next(p for p in paths if p.is_file()),size)

def clip(root,roles,scores,course,out):
    pair=[course+"-before",course+"-after"]
    folders=[root/roles[name] for name in pair]
    cameras=[{round(t*20):key for p in json.loads((f/"pictures.json").read_bytes())
              for t,key in p["recent"]} for f in folders]
    turns=[{r["frame"]:r for r in map(json.loads,(f/"turns.jsonl").read_text().splitlines())} for f in folders]
    if set(cameras[0])!=set(cameras[1]) or sorted(cameras[0])!=list(range(1,597)):
        raise ValueError("Incomplete paired camera")
    out.parent.mkdir(parents=True,exist_ok=True)
    args=["ffmpeg","-hide_banner","-loglevel","error","-n","-f","rawvideo","-pixel_format","rgb24",
          "-video_size","1200x760","-framerate","20","-i","-","-c:v","libx264","-preset","fast","-crf","20",
          "-pix_fmt","yuv420p","-movflags","+faststart",str(out)]
    enc=subprocess.Popen(args,stdin=subprocess.PIPE)
    title,head,small=font(31,True),font(23,True),font(18)
    counts=[0,0]
    for tick in range(1,597):
        canvas=Image.new("RGB",(1200,760),"#10222d")
        d=ImageDraw.Draw(canvas)
        d.text((32,18),"Flying through pipe gaps",fill="white",font=title)
        d.text((1168,28),f"Organizer practice   /   {tick/20:.1f} s",anchor="ra",fill="#bdcbd4",font=small)
        d.line((32,69,1168,69),fill="#3a505d")
        for i,key in enumerate(pair):
            x=32+i*598
            name=("Previous contest notebook","SDCP with timed flaps")[i]
            color=("#c3cfde","#a9eece")[i]
            d.text((x,84),name,fill=color,font=head)
            visible=[r for r in scores[key]["changes"] if r["frame"]<=tick]
            if visible:
                d.text((x+536,87),f"Score  {visible[-1]['score']}",anchor="ra",fill="white",font=small)
            with Image.open(folders[i]/"pictures"/(cameras[i][tick]+".jpg")) as im:
                w,h=im.size
                court=im.crop(((w-480)//2,max(0,(h-640)//2),(w+480)//2,min(h,(h+640)//2)))
                court.thumbnail((480,562),Image.Resampling.LANCZOS)
                canvas.paste(court,(x+(536-court.width)//2,127))
            turn=turns[i].get(tick)
            if turn:
                steps=turn["params"].get("steps",[])
                counts[i]+=int(turn["params"].get("key")=="Space" or any("Space" in step.get("keys",[]) for step in steps))
            d.text((x,705),f"Flap commands  {counts[i]}",fill=color,font=small)
        d.line((598,89,598,716),fill="#3a505d")
        enc.stdin.write(canvas.tobytes())
    enc.stdin.close()
    if enc.wait():raise RuntimeError("Video encoding failed")
    return {"frames":596,"fps":20,"flap_commands":counts,"course":course}

if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("scores",type=Path)
    parser.add_argument("course")
    parser.add_argument("out",type=Path)
    a=parser.parse_args()
    roles=json.loads(Path(__file__).with_name("final-roles.json").read_bytes())
    print(json.dumps(clip(a.root,roles,json.loads(a.scores.read_bytes()),a.course,a.out)))
