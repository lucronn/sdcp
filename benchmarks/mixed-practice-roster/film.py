"""Show both original Mac cameras on the same game clock for every handoff."""
from argparse import ArgumentParser
from bisect import bisect_right
from functools import lru_cache
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont, ImageOps

HERE = Path(__file__).resolve().parent
FONTS = HERE.parents[1]/"site/fonts"
TITLES = {"off_line":"Off Line", "blarglike":"Blarglike", "columns":"Connect Four", "warehouse":"Sokoban",
          "asteroid_capitalist":"Asteroid Capitalist", "cavebots":"Cavebots",
          "memory_hard":"Simon · Hard", "memory_easy":"Simon · Easy"}
WIDTH, HEIGHT, FPS = 1140, 650, 20
PAPER, INK, MUTED, TEAL, RULE = "#faf8f2", "#193333", "#49615c", "#00684e", "#c7d2cd"
ROLES = ("selected","trial")


@lru_cache(maxsize=12)
def font(size,bold=False):
    return ImageFont.truetype(str(FONTS/("dm-sans-bold.ttf" if bold else "dm-sans.ttf")),size)


@lru_cache(maxsize=96)
def panel(path):
    with Image.open(path) as image:
        return ImageOps.contain(image.convert("RGB"),(528,310),method=Image.Resampling.LANCZOS)


def result_text(row,frame):
    result=row["result"]
    if result["kind"]=="memory":
        count=sum(r["completed"] and r["last"]<frame for r in result["details"]["rounds"])
        return f"{count} completed " + ("round" if count==1 else "rounds")
    if result["kind"]=="columns":
        game=result["details"]
        if game["terminal_frame"] and frame>=game["terminal_frame"]:
            return game["outcome"].capitalize() + f' · {game["player_drops"]} drops'
        return f'{sum(move["side"]=="player" and move["frame"]<=frame for move in game["moves"])} player drops'
    if result["kind"]=="warehouse":
        win=result["details"]["win"]
        if win and frame>=win["frame"]:
            return f'All {win["crates"]} crates home · {win["seconds"]:.1f} s'
        return "Moving crates onto goals"
    if result["kind"]=="public":
        score=result["reading"]
        if frame==row["last"] and score["value"] is not None:
            bound="At least " if score["lower_bound"] else ""
            return f'{bound}{score["value"]} {score["unit"].replace("_"," ")}'
        return "Organizer game camera"
    return "Incomplete camera delivery"


def render(records, scores, storage, target):
    order=scores["selected"]["order"]
    target.parent.mkdir(parents=True,exist_ok=True)
    command=["ffmpeg","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{WIDTH}x{HEIGHT}",
             "-r",str(FPS),"-i","pipe:0","-an","-c:v","libx264","-preset","fast","-crf","20","-pix_fmt",
             "yuv420p","-movflags","+faststart",str(target)]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as encoder:
        for idx,name in enumerate(order):
            paths = {}
            for role in ROLES:
                folder=records/role/"games"/name
                packets=json.loads((folder/"pictures.json").read_bytes())
                paths[role]={round(t*20):folder/"pictures"/(key+".jpg") for p in packets for t,key in p["recent"]}
            ordered={r:sorted(paths[r]) for r in ROLES}
            for f in range(4*FPS):
                tick=round(1+595*min(f/(3*FPS-1),1))
                page=Image.new("RGB",(WIDTH,HEIGHT),PAPER)
                ink=ImageDraw.Draw(page)
                ink.text((28,17),f"One process per notebook   /   Episode {idx+1} of {len(order)}",
                         font=font(24),fill=MUTED)
                ink.text((25,55),TITLES[name],font=font(47,True),fill=INK)
                if name.startswith("memory_"):
                    caption="Same menu on both screens. Watch which player gets past it."
                elif name=="columns":
                    caption="Anonymous game. Each player drop is checked against an accepted click."
                elif name=="warehouse":
                    caption="Anonymous game. The final push and the win screen must agree."
                else:
                    actions=scores["comparison"][name]["actions"]
                    caption=f'Public game. Both notebooks chose the same move on {actions["matching"]} of {actions["shared"]} turns.'
                ink.text((29,123),caption,font=font(23),fill=MUTED)
                ink.text((1109,83),f"{tick/20:.1f} s",font=font(34,True),fill=TEAL,anchor="rm")
                for j,role in enumerate(ROLES):
                    x=28+j*551
                    ink.text((x,177),("Installed player","Experimental player")[j],font=font(26,True),fill=INK)
                    at=ordered[role][max(0,bisect_right(ordered[role],tick)-1)]
                    photo=panel(paths[role][at])
                    ink.rectangle((x,224,x+528,534),fill="#172522")
                    page.paste(photo,(x+(528-photo.width)//2,224+(310-photo.height)//2))
                    label=result_text(scores[role]["episodes"][name],at)
                    ink.text((x,554),label,font=font(27,True),fill=TEAL if j else INK)
                for k in range(len(order)):
                    x=28+k*136
                    ink.rectangle((x,619,x+124,625),fill=TEAL if k<=idx else RULE)
                encoder.stdin.write(page.tobytes())
        totals=storage["totals"]
        ending=Image.new("RGB",(WIDTH,HEIGHT),PAPER)
        ink=ImageDraw.Draw(ending)
        ink.text((34,33),"Practice recorder  /  Mac",font=font(25),fill=MUTED)
        ink.text((30,91),"Two complete recordings. Less disk.",font=font(46,True),fill=INK)
        ink.text((34,176),"Matching JPEGs can share a file after their bytes are checked.",font=font(30),fill=MUTED)
        for i,(label,size) in enumerate((("Ordinary recording",totals["ordinary_allocated"]),
                                         ("Share verified pictures",totals["linked_allocated"]))):
            y=263+i*112
            ink.text((35,y),label,font=font(27,True),fill=INK)
            ink.text((1102,y),f"{size/1e6:.1f} MB",font=font(29,True),fill=INK,anchor="ra")
            end=35+round(1067*size/totals["ordinary_allocated"])
            ink.rounded_rectangle((35,y+47,end,y+68),radius=5,fill=TEAL if i else MUTED)
        ink.text((35,532),f'{totals["shared_files"]:,} matching JPEGs across eight episodes.',font=font(30,True),fill=TEAL)
        ink.text((35,584),"Every image stayed readable after the test reference was deleted.",font=font(24),fill=MUTED)
        still=ending.tobytes()
        for _ in range(4*FPS):
            encoder.stdin.write(still)
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("ffmpeg failed")


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("records",type=Path)
    cli.add_argument("scores",type=Path)
    cli.add_argument("storage",type=Path)
    cli.add_argument("target",type=Path)
    args=cli.parse_args()
    render(args.records,json.loads(args.scores.read_bytes()),json.loads(args.storage.read_bytes()),args.target)
