"""Put the two original game views side by side at their recorded five observations per second."""
import argparse
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageStat
from verify_live import reference

ORIGINAL_LABELS = ("First portable notebook", "Browser digit reference")
WIDTH, HEIGHT, TILE = 920, 516, 328
PANELS = [(66, 100), (526, 100)]


def rows(live, role, side):
    return [json.loads(r) for r in (live/f"{role}-{side}/turns.jsonl").read_bytes().splitlines()]


@lru_cache(maxsize=80)
def picture(file, side, width, y0):
    assert sha256(file.read_bytes()).hexdigest() == file.stem
    with Image.open(file) as original:
        surface = original.convert("RGB").resize((width,700), Image.Resampling.BOX)
    half = (side*48)//2+13
    cy = y0+(side-1)*24
    return surface.crop((width//2-half,cy-half,width//2+half,cy+half)).resize((TILE,TILE),Image.Resampling.LANCZOS)


def caption(row, count, side):
    number = row["board"][row["clicked_cell"]] if "clicked_cell" in row else None
    if number is not None:
        action = f"Sliding tile {number}"
    elif row["board"] == [*range(1,side*side),0]:
        action = "Solved"
    else:
        action = "Waiting"
    return f"{count} confirmed move{'s' if count!=1 else ''}   /   {action}"


def frames(live, side, labels=ORIGINAL_LABELS):
    width = {3:840,4:800}[side]
    runs = [rows(live,role,side) for role in ("parent","candidate")]
    y,_ = reference((live/f"reference-{side}-{width}.jpg").read_bytes(),side,width)
    fonts = {size:ImageFont.load_default(size=size) for size in [18,22,30]}
    confirmed = [0,0]
    prior = [None,None]
    for index in range(max(map(len,runs))):
        left,right = (run[min(index,len(run)-1)] for run in runs)
        live_clock = max(left['seconds'],right['seconds'])
        canvas=Image.new("RGB",(WIDTH,HEIGHT),"#101c28")
        pen=ImageDraw.Draw(canvas)
        pen.text((35,20),f"Fifteen  /  {side} x {side}",font=fonts[30],fill="#f5f4ef")
        pen.text((882,28),f"Game clock   {live_clock:.1f} s",font=fonts[22],fill="#dbe5ed",anchor="ra")
        pen.line((459,72,459,478),fill="#43505b")
        for i,(role,row,label) in enumerate(zip(("parent","candidate"),(left,right),labels)):
            if prior[i] is not None and row["board"]!=prior[i]["board"]:
                confirmed[i]+=1
            prior[i]=row
            x,y_panel=PANELS[i]
            pen.text((x+TILE//2,75),label,font=fonts[22],fill="#d6e5ea" if i==0 else "#86e2bb",anchor="ma")
            crop=picture(live/f"{role}-{side}/pictures"/(row["jpeg"]+".jpg"),side,width,y)
            canvas.paste(crop,(x,y_panel))
            pen.text((x+TILE//2,452),(f"Solved at {row['seconds']:.1f} s" if index >= len(runs[i]) and row["board"] == [*range(1,side*side),0] else caption(row,confirmed[i],side)),font=fonts[18],fill="#edf2f4",anchor="ma")
        yield canvas


def render(live, side, target, labels=ORIGINAL_LABELS):
    args=["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24",
          "-s",f"{WIDTH}x{HEIGHT}","-r","5","-i","pipe:0","-an","-c:v","libx264","-pix_fmt","yuv420p",
          "-crf","18","-movflags","+faststart",str(target)]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as writer:
        for canvas in frames(live,side,labels):
            writer.stdin.write(canvas.tobytes())
        writer.stdin.close()
        if writer.wait():
            raise RuntimeError("FFmpeg could not encode the two game views")


def verify(live, side, target, labels=ORIGINAL_LABELS):
    args=["ffmpeg","-v","error","-i",str(target),"-f","rawvideo","-pix_fmt","rgb24","pipe:1"]
    maximum=0
    count=0
    with subprocess.Popen(args,stdout=subprocess.PIPE) as decoder:
        for expected in frames(live,side,labels):
            raw = decoder.stdout.read(WIDTH*HEIGHT*3)
            assert len(raw)==WIDTH*HEIGHT*3
            actual=Image.frombytes("RGB",(WIDTH,HEIGHT),raw)
            for x,y in PANELS:
                box=(x,y,x+TILE,y+TILE)
                difference=ImageChops.difference(actual.crop(box),expected.crop(box))
                maximum=max(maximum,*ImageStat.Stat(difference).mean)
            count+=1
        assert not decoder.stdout.read(1) and decoder.wait()==0
    info=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v",
        "-show_entries","stream=width,height,nb_frames,avg_frame_rate,duration","-of","json",str(target)]))["streams"][0]
    assert (info["width"],info["height"],info["avg_frame_rate"],int(info["nb_frames"]))==(WIDTH,HEIGHT,"5/1",count)
    assert maximum<5
    return dict(file=target.name,sha256=sha256(target.read_bytes()).hexdigest(),frames=count,
                duration_s=float(info["duration"]),fps=5,maximum_panel_mean_error_0_to_255=round(maximum,3))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("live",type=Path)
    cli.add_argument("output",type=Path)
    cli.add_argument("--check",action="store_true")
    args=cli.parse_args()
    args.output.mkdir(exist_ok=True)
    results=[]
    for side in [3,4]:
        dest=args.output/f"same-{side}x{side}.mp4"
        if not args.check:
            render(args.live,side,dest)
        results.append(verify(args.live,side,dest))
    print(json.dumps(results,indent=2))
