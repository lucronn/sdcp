"""Render original game pictures with the corresponding independently scored cues and clicks."""
from argparse import ArgumentParser
from functools import lru_cache
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

HERE=Path(__file__).resolve().parent
FONTS=HERE.parents[2]/"site/fonts"
PAPER,INK,MUTED="#f6f4ed","#1c2934","#465768"
COLORS={"red":("#be4435","white"),"green":("#5bb659","#101d16"),"blue":("#514ccc","white"),
        "yellow":("#f0d852","#282514")}
WIDTH, HEIGHT=1080, 600


@lru_cache
def font(size,bold=False):
    return ImageFont.truetype(str(FONTS/("dm-sans-bold.ttf" if bold else "dm-sans.ttf")),size)


@lru_cache(maxsize=120)
def board(path):
    with Image.open(path) as jpg:
        return jpg.convert("RGB").crop((136,141,584,589)).resize((404,404),Image.Resampling.LANCZOS)


def text(draw,point,words,size,*,bold=False,color=INK):
    draw.text(point,words,font=font(size,bold),fill=color)


def swatches(draw, x, y, colors):
    for i,name in enumerate(colors):
        left=x+(i%7)*74
        top=y+(i//7)*45
        fill,fg=COLORS[name]
        draw.rounded_rectangle((left,top,left+66,top+35),radius=7,fill=fill)
        draw.text((left+33,top+17),name,font=font(15,True),fill=fg,anchor="mm")


def capture_frames(path):
    packets=json.loads((path/"pictures.json").read_bytes())
    return {round(t*20):key for p in packets for t,key in p["recent"]}


def shot(case,path,pictures,row,round_result,frame,headline):
    seconds=frame/20
    im=Image.new("RGB",(WIDTH,HEIGHT),PAPER)
    d=ImageDraw.Draw(im)
    text(d,(35,19),headline,36,bold=True)
    text(d,(37,77),"Watch the pads light up. Click them back in the same order.",21,color=MUTED)
    im.paste(board(path/"pictures"/(pictures[frame]+".jpg")),(36,136))
    text(d,(37,551),f"Game {case.upper()}    ·    {seconds:.2f} game seconds",21,bold=True)
    text(d,(484,151),f"Round {round_result['counter']}",29,bold=True)
    text(d,(484,222),"Flashes shown by the game",22)
    cues=[s["color"] for s in round_result["cues"] if s["start"]<=seconds]
    swatches(d,484,265,cues)
    text(d,(484,344),"Clicks accepted from SDCP",22)
    accepted=[a["color"] for a in round_result["clicks"] if a["applied_s"]<=seconds]
    swatches(d,484,386,accepted)
    level=max((int(k) for k,t in row["first_seen_s"].items() if t<=seconds),default=0)
    text(d,(484,492),f"Pictured counter    {level}",25,bold=True)
    return im


def finish(results):
    im=Image.new("RGB",(WIDTH,HEIGHT),PAPER)
    d=ImageDraw.Draw(im)
    text(d,(50,38),"Thirty seconds on each board",37,bold=True)
    text(d,(51,108),"Highest counter visible in two consecutive pictures",22,color=MUTED)
    for x,label in ((54,"Game"),(340,"Previous notebook"),(732,"Sequence player")):
        text(d,(x,195),label,23,bold=True)
    for i,(case,g) in enumerate(results["games"].items()):
        y=253+i*76
        text(d,(54,y),case.upper()+("  ·  new seed" if case=="c" else ""),25)
        text(d,(365,y),str(g["release"]["pictured_peak"]),30,bold=True)
        text(d,(785,y),str(g["trial"]["pictured_peak"]),30,bold=True)
    text(d,(53,516),"Public organizer practice on Linux",21,color=MUTED)
    return im


def render(root,result,target):
    games=result["games"]
    clips=[]
    for case,label,n in (("a","Two flashes in order",2),("b","A different second flash",2),
                         ("c","The longest round on a fresh board",None)):
        row=games[case]["trial"]
        proven=[r for r in row["rounds"] if r["matches"]]
        r=next((r for r in proven if r["counter"]==n),proven[-1])
        last=row["first_seen_s"][str(r["counter"]-1)]
        start=max(1,round((last-.25)*20))
        end=min(596,round((r["first_seen_s"]+.65)*20))
        clips.append((case,label,r,start,end))
    chapter={}
    frame_count=0
    cmd=["ffmpeg","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{WIDTH}x{HEIGHT}",
         "-r","20","-i","-","-an","-c:v","libx264","-crf","19","-pix_fmt","yuv420p","-movflags","+faststart",str(target)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for case,label,r,start,end in clips:
            path=root/case/(case+"-trial")
            frames=capture_frames(path)
            chapter[case]=dict(starts=frame_count/20,link=int(frame_count/20)+1,source_start=start/20,
                               source_end=end/20,counter=r["counter"])
            for frame in range(start,end+1):
                img=shot(case,path,frames,games[case]["trial"],r,frame,label)
                proc.stdin.write(img.tobytes())
                frame_count+=1
        chapter["scores"]=dict(starts=frame_count/20,link=int(frame_count/20)+1)
        pixels=finish(result).tobytes()
        for _ in range(80):
            proc.stdin.write(pixels)
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("ffmpeg failed")
    return dict(width=WIDTH,height=HEIGHT,seconds=(frame_count+80)/20,chapters=chapter)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("games",type=Path)
    cli.add_argument("output",type=Path)
    args=cli.parse_args()
    result=json.loads((HERE/"results.json").read_bytes())
    chapters=render(args.games,result,args.output)
    (HERE/"film.json").write_text(json.dumps(chapters,indent=2)+"\n")
