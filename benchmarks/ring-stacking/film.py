"""Show the original cameras and verified transfers from each pair of games."""
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont, ImageOps

HERE=Path(__file__).resolve().parent
FONTS=HERE.parents[1]/"site/fonts"
BG="#eeeae2"
INK="#1a2524"
ACCENT="#156b52"
FAINT="#556561"


@lru_cache
def font(size,bold=False):
    return ImageFont.truetype(str(FONTS/("dm-sans-bold.ttf" if bold else "dm-sans.ttf")),size)


@lru_cache(maxsize=120)
def camera(path, key):
    data=path.read_bytes()
    assert sha256(data).hexdigest()==key
    with Image.open(path) as img:
        original=img.convert("RGB")
    return ImageOps.contain(original,(562,367),Image.Resampling.LANCZOS)


def footage(folder,card):
    rows=[json.loads(l) for l in (folder/"turns.jsonl").read_bytes().splitlines()]
    images={round(s*20):key for c in json.loads((folder/"pictures.json").read_bytes()) for s,key in c["recent"]}
    keys={row["previous"]["run_frame"]:(rows[i-1]["params"].get("key","Click"))
          for i,row in enumerate(rows) if i and rows[i-1]["tool"]!="skip" and row["previous"]["ok"]}
    return folder,card,images,keys


def render(chapters, destination):
    destination.parent.mkdir(parents=True,exist_ok=True)
    args=["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1280x720","-r","20","-i","-",
          "-an","-c:v","libx264","-threads","2","-preset","veryfast","-crf","18","-pix_fmt","yuv420p",
          "-movflags","+faststart",str(destination)]
    sources=[]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as encoder:
        for folder_a,folder_b,score_a,score_b in chapters:
            data=[footage(p,json.loads(c.read_bytes())) for p,c in ((folder_a,score_a),(folder_b,score_b))]
            parent, trial = data[0][1],data[1][1]
            assert parent["case"]==trial["case"] and parent["seed"]==trial["seed"] and trial["complete_schedule"]
            rings = 4 if trial["case"]=="four" else 3
            minimum=2**rings-1
            if not trial["completed"]:
                raise ValueError("Use a completed board for the solution replay")
            last=min(round(trial["first_final_s"]*20)+28,max(data[1][2]),max(data[0][2]))
            frames=list(range(1,last+1,2))
            for j,n in enumerate(frames):
                canvas=Image.new("RGB",(1280,720),BG)
                d=ImageDraw.Draw(canvas)
                d.text((37,15),"Can it move the whole stack?",font=font(42,True),fill=INK)
                subtitle=("Use + to set up four rings, then finish on the rightmost peg" if rings==4 else
                          "Three rings   /   Seven moves to solve   /   Finish on the rightmost peg")
                d.text((40,77),subtitle,
                       font=font(23),fill=FAINT)
                for i,(path,card,images,keys) in enumerate(data):
                    x=36+i*609
                    d.rounded_rectangle((x,132,x+593,648),radius=16,fill="#fbfaf6")
                    d.text((x+15,143),("Previous contest notebook","Ring puzzle trial")[i],font=font(23,True),fill=INK)
                    d.rectangle((x+15,192,x+577,559),fill="black")
                    key=images[n]
                    pic=camera(path/"pictures"/(key+".jpg"),key)
                    canvas.paste(pic,(x+15+(562-pic.width)//2,192+(367-pic.height)//2))
                    moves=sum(1 for move in card["transfers"] if move["legal_and_delivered"] and move["frame"]<=n)
                    done=card["completed"] and n>=round(card["first_final_s"]*20)
                    label=f"Solved in {card['first_final_s']:.2f} s" if done else f"{moves} / {minimum} transfers"
                    d.text((x+15,572),label,font=font(28,True),fill=ACCENT if done else INK)
                    latest=next((keys[f] for f in reversed(keys) if f<=n),None)
                    count=next(e["count"] for e in reversed(card["setup"]) if e["frame"]<=n)
                    drops=moves+sum(entry["frame"]<=n for entry in card["same_peg_returns"])
                    d.text((x+16,615),f"{count} rings      /      {drops} drops      /      Last input   {latest or 'None'}",
                           font=font(17),fill=FAINT)
                d.text((39,670),f"Game clock   {n/20:.2f} s",font=font(21,True),fill=INK)
                d.text((690,672),"Original game cameras   /   2× playback",font=font(19),fill=FAINT)
                repeat=1+(14 if j==0 else 25 if j==len(frames)-1 else 0)
                buf=canvas.tobytes()
                for _ in range(repeat):
                    encoder.stdin.write(buf)
                sources.append([trial["case"],n,repeat,data[0][2][n],data[1][2][n]])
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Movie encoding failed")
    return {"fps":20,"encoded_frames":sum(row[2] for row in sources),"sha256":sha256(destination.read_bytes()).hexdigest(),
            "source_frames":sources}


if __name__=="__main__":
    out,*parts=[Path(s).resolve() for s in sys.argv[1:]]
    if not parts or len(parts)%4:
        raise SystemExit("output.mp4 followed by sets of parent-game, trial-game, parent-card, trial-card")
    print(json.dumps(render([parts[i:i+4] for i in range(0,len(parts),4)],out),indent=2))
