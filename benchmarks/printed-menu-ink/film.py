"""Make the comparison from hashed browser menus and both players' delivered game pictures."""
from hashlib import sha256
from io import BytesIO
from itertools import chain
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageFont
from build import BENCH, HERE, OPTICS, read

SIZE=(1120,632)
PAPER,INK,MUTED,GREEN="#F7F4EC","#142B24","#526057","#14624B"
FONTS=BENCH.parent/"site/fonts"


def text(d,xy,s,n,bold=False,color=INK):
    font=ImageFont.truetype(str(FONTS/("dm-sans-bold.ttf" if bold else "dm-sans.ttf")),n)
    d.text(xy,s,font=font,fill=color)


def page(title,sub):
    frame=Image.new("RGB",SIZE,PAPER)
    d=ImageDraw.Draw(frame)
    text(d,(35,20),title,41,True)
    text(d,(36,84),sub,23,color=MUTED)
    return frame,d


def camera(blob,key):
    if sha256(blob).hexdigest()!=key:
        raise ValueError("Camera differs from its recorded digest")
    with Image.open(BytesIO(blob)) as im:
        return im.convert("RGB")


def menu_frame(records):
    before,after=(read(records/(role+"-panel.json"))["known24"] for role in ("previous","trial"))
    cases=read(OPTICS/"fresh-panel.json")["cases"]
    idx=next(i for i,(b,a) in enumerate(zip(before,after)) if not b["correct"] and a["correct"] and a["expected"] is not None)
    case=cases[idx]
    assert before[idx]["selected"] is None and after[idx]["selected"]==case["expected"]
    key=case["camera"]
    with ZipFile(OPTICS/"fresh-pictures.zip") as z:
        im=camera(z.read(key+".jpg"),key)
    frame,d=page("The right button was already readable.",f'The task on this recorded menu was to choose “{case["requested"]}”.')
    positions=(40,585)
    for i,(x,box) in enumerate(zip(positions,case["boxes"])):
        patch=im.crop(tuple(box))
        h=round(475*patch.height/patch.width)
        frame.paste(patch.resize((475,h),Image.Resampling.LANCZOS),(x,220))
        text(d,(x,166),"Requested button" if i==case["expected"] else "Other button",26,True)
    text(d,(40,399),"Earlier reader",26,True)
    text(d,(585,399),"Revised reader",26,True)
    text(d,(40,452),"Waited",46,True)
    text(d,(585,452),"Chose the requested button",33,True,GREEN)
    text(d,(40,558),"Both players received the same JPEG. The box crops above are the original pixels.",22,color=MUTED)
    return frame


def game_camera(root,role):
    base=root/"unique"/role
    history={}
    turns=[json.loads(line) for line in (base/"turns.jsonl").read_bytes().splitlines()]
    records=read(base/"pictures.json")
    for p,c in zip(records,(json.loads(s) for s in (base/"camera-requests.jsonl").read_bytes().splitlines()),strict=True):
        for secs,key in (*c["history"],*p["recent"]):
            frame=round(secs*20)
            if history.setdefault(frame,key)!=key:
                raise ValueError("Conflicting camera pictures")
    return base,history,turns


def game_pages(root):
    sides=[game_camera(root,role) for role in ("previous","trial")]
    cache={}
    for tick in range(1,597,8):
        page_,d=page("Could it use the button in a live game?",'The game said to click the button labeled “Close Panel” to start.')
        for x,(base,history,turns),name in zip((36,577),sides,("Earlier player","Revised player"),strict=True):
            text(d,(x,139),name,26,True)
            if tick in history:
                key=history[tick]
                if key not in cache:
                    original=camera((base/"pictures"/(key+".jpg")).read_bytes(),key)
                    cache[key]=original.resize((505,328), Image.Resampling.LANCZOS)
                page_.paste(cache[key],(x,190))
            else:
                text(d,(x,315),"Camera frame unavailable",23,color=MUTED)
            count=sum(t["tool"]=="click" and t["frame"]<=tick for t in turns)
            text(d,(x,529),f"{count} clicks requested",25,True)
        text(d,(36,586),f"Game clock   {tick/20:.1f} s       Same seed and opening picture",21,color=MUTED)
        yield page_, .16


def render(root,records,dest):
    games=read(records/"games.json")
    panels=read(records/"panels.json")
    with TemporaryDirectory() as tmp:
        folder=Path(tmp)
        frame,d=page("What transferred?", "The same frozen notebook played both games and saw all 32 new browser menus.")
        a,b=games["unique"]["previous"],games["unique"]["trial"]
        p,q=(panels["fresh32"][r] for r in ("previous","trial"))
        for y,name,left,right in (
            (203,"Confirmed game rounds",a["rounds"],b["rounds"]),
            (296,"Available new buttons found",f"{p['found']}/16",f"{q['found']}/16"),
            (389,"Wrong choices on new menus",p["wrong"],q["wrong"])):
            text(d,(40,y),name,26,True)
            text(d,(613,y-11),str(left),39,True)
            text(d,(886,y-11),str(right),39,True,GREEN)
        text(d,(593,136),"Earlier",25,True);text(d,(861,136),"Revised",25,True)
        text(d,(40,544),f'Duplicate-label game     Earlier {games["duplicate"]["previous"]["clicks"]} clicks     ·     Revised {games["duplicate"]["trial"]["clicks"]} clicks',24,color=MUTED)
        frames=chain([(menu_frame(records),4.5)], game_pages(root), [(frame,5.0)])
        lines=[];duration=0
        for i,(im,seconds) in enumerate(frames):
            im.save(folder/f"{i}.png");lines.extend([f"file '{i}.png'",f"duration {seconds}"]);duration+=seconds
        lines.append(f"file '{i}.png'");(folder/"frames.txt").write_text("\n".join(lines)+"\n")
        dest.parent.mkdir(parents=True,exist_ok=True)
        subprocess.run(["ffmpeg","-loglevel","error","-y","-f","concat","-safe","0","-i","frames.txt","-vf","fps=25,format=yuv420p",
                        "-c:v","libx264","-crf","19","-threads","2","-t",str(duration),"-movflags","+faststart",dest],cwd=folder,check=True)


if __name__=="__main__":
    render(*(Path(v).resolve() for v in sys.argv[1:]))
