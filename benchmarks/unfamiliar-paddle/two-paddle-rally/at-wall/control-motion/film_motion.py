"""Show the two actual cameras and the photographed evidence used to change controls."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess

from PIL import Image, ImageDraw, ImageFont
from match import HERE

FILM = run_path(str(HERE.parents[1]/"film.py"))
FONTS = HERE.parents[4]/"site/fonts"
INK, PAPER, GREEN, GOLD = "#182e28", "#f4f3ec", "#15634b", "#a54c19"


def font(size, bold=False):
    return ImageFont.truetype(str(FONTS/("dm-sans-bold.ttf" if bold else "dm-sans.ttf")),size)


def key_name(key):
    return {"ArrowUp":"Up arrow","ArrowDown":"Down arrow"}.get(key,key.upper())


def jpeg(folder,key):
    path=folder/"pictures"/(key+".jpg")
    assert sha256(path.read_bytes()).hexdigest()==key
    with Image.open(path) as image:
        return image.convert("RGB")


def render(root,scorecard,movie):
    data=json.loads(scorecard.read_bytes())
    assert all(data[role]["complete"] for role in ("selected","trial"))
    title,head,label,small=font(35,True),font(24,True),font(19),font(16)
    columns=[]
    for role,x,heading in (("selected",25,"Trust the instructions"),("trial",571,"Check what actually moved")):
        folder=root/("handoff-"+role)
        keys={row["frame"]:row["params"].get("keys",[]) for row in
              (json.loads(line) for line in (folder/"turns.jsonl").read_bytes().splitlines())}
        columns.append((x,heading,folder,FILM["load"](folder),data[role],keys))
    movie.parent.mkdir(parents=True,exist_ok=True)
    args=["ffmpeg","-y","-v","error","-f","rawvideo","-pix_fmt","rgb24","-s","1120x686","-r","20",
          "-i","pipe:0","-an","-c:v","libx264","-crf","17","-pix_fmt","yuv420p","-movflags","+faststart",str(movie)]
    corrections=data["corrections"]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as ff:
        for tick in [*range(1,1197,2),1196]:
            t=tick/20
            frame=Image.new("RGB",(1120,686),PAPER)
            d=ImageDraw.Draw(frame)
            d.text((25,12),"The controllers switch during the game.",font=title,fill=INK)
            d.text((26,66),"Both players get the same instructions and opening court.",font=label,fill=INK)
            d.text((1093,66),f"{t:04.1f} s   /   2×",font=label,fill=INK,anchor="ra")
            for i,(x,heading,folder,photos,score,keys) in enumerate(columns):
                d.text((x,108),heading,font=head,fill=INK)
                scene=jpeg(folder,photos[tick]).resize((522,370),Image.Resampling.LANCZOS)
                frame.paste(scene,(x,147))
                d.rectangle((x-1,146,x+522,517),outline="#9caba0")
                _,best,misses,_=FILM["board_state"](score["events"],t)
                returned=sum(mark["kind"]=="return" and mark["t"]<=t for mark in score["events"])
                key=" + ".join(key_name(k) for k in keys.get(tick//4*4,[])) or "—"
                d.text((x,529),f"Key request   {key}",font=small,fill=INK)
                d.text((x,563),f"Returns  {returned}     Longest  {best}     Misses  {misses}",font=head,fill=INK)
            switched=tick>=data["trial"]["switch_frame"]
            d.line((25,613,1094,613),fill="#c3cec4",width=2)
            if not switched:
                note="Arrow keys move the left paddle. W and S move the right."
            else:
                note="The game switched the controls. Arrow keys now move the right paddle."
                for flip in corrections:
                    for evidence in flip["evidence"]:
                        if evidence["confirmed"]<=tick<evidence["confirmed"]+23:
                            delta=abs(evidence["pictures"][-1]["centers"][int(evidence["moving_side"]=="right")]
                                      -evidence["pictures"][0]["centers"][int(evidence["moving_side"]=="right")])
                            note=f'{key_name(evidence["key"])} moved the {evidence["moving_side"]} paddle {evidence["direction"]} {delta:g} px.'
                    if flip["frame"]+23<=tick:
                        note=f'At {flip["seconds"]:.2f} s the player changed its key assignments.'
            d.text((25,633),note,font=font(22,True),fill=GREEN if corrections and tick>=corrections[0]["frame"] else GOLD if switched else INK)
            ff.stdin.write(frame.tobytes())
        ff.stdin.close()
        if ff.wait():
            raise RuntimeError("Film encoder failed")


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for arg in ("games","scorecard","movie"):
        p.add_argument(arg,type=Path)
    a=p.parse_args()
    render(a.games,a.scorecard,a.movie)
