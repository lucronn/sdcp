"""Show the same notebook before and after the real organizer episode boundary."""
import argparse
from bisect import bisect_right
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont


def face(size,bold=False):
    choices=[Path("/System/Library/Fonts/Supplemental")/("Arial Bold.ttf" if bold else "Arial.ttf"),
             Path("/usr/share/fonts/truetype/dejavu")/("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")]
    return ImageFont.truetype(str(next(f for f in choices if f.is_file())),size)


def movie(circuit, report, events, dest):
    assert report["same_listener"] and report["order"]==["field-a","board"]
    games={}
    for name in report["order"]:
        folder=circuit/"games"/name
        pictures={round(t*20):key for packet in json.loads((folder/"pictures.json").read_bytes()) for t,key in packet["recent"]}
        moves={r["frame"]:r for r in map(json.loads,(folder/"turns.jsonl").read_bytes().splitlines())}
        games[name]=folder,pictures,moves
    cut=[("field-a",n,"Real time") for n in range(1000,1105)]
    cut += [("field-a",n,"Real time") for n in range(1650,1730)]
    cut += [("field-a",1796,"End of first episode")] * 24
    win=round(report["games"]["board"]["won_s"]*20)
    cut += [("board",n,"2× speed") for n in range(2,win+8,2)]
    cut += [("board",win+8,"Solved board")] * 45
    fonts=[face(42,True),face(25),face(30,True),face(46,True),face(20),face(28)]
    dest.parent.mkdir(parents=True,exist_ok=True)
    command=["ffmpeg","-v","error","-y","-f","rawvideo","-pixel_format","rgb24","-video_size","1280x720","-framerate","20",
             "-i","-","-c:v","libx264","-crf","18","-preset","fast","-pix_fmt","yuv420p","-movflags","+faststart",str(dest)]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as enc:
        for game,n,mode in cut:
            folder,pictures,moves=games[game]
            b=Image.new("RGB",(1280,720),"#18282c"); draw=ImageDraw.Draw(b)
            draw.text((42,25),"One notebook, two games",font=fonts[0],fill="white")
            first=game=="field-a"
            draw.text((44,97),"01   Dinosaur" if first else "02   Fifteen",font=fonts[2],fill="#aee1c3" if first else "#b8d7ff")
            draw.text((1235,105),mode,font=fonts[1],fill="#c6d3d4",anchor="ra")
            draw.rectangle((44,170,813,648),fill="white")
            with Image.open(folder/"pictures"/(pictures[n]+".jpg")) as source:
                if first:
                    original=source.crop((0,45,800,280)).resize((770,226),Image.Resampling.LANCZOS)
                    b.paste(original,(44,255))
                else:
                    original=source.crop((283,153,557,439)).resize((446,465),Image.Resampling.NEAREST)
                    b.paste(original,(206,175))
            x=872
            draw.text((x,210),"Game clock",font=fonts[4],fill="#b8c9c9")
            draw.text((x,244),f"{n/20:.2f} s",font=fonts[3],fill="white")
            draw.text((x,348),"Groups cleared" if first else "Confirmed slides",font=fonts[4],fill="#b8c9c9")
            draw.text((x,380),str(bisect_right(events[game],n)),font=fonts[3],fill="#aee1c3" if first else "#b8d7ff")
            prev=moves.get(n-n%4)
            action="Awaiting first turn"
            if prev:
                if prev["tool"]=="sequence": action="Queue jump"
                elif prev["tool"]=="press_key": action=prev["params"]["key"].replace("Arrow","Arrow ")
                else: action="Wait"
            draw.text((x,492),"Recorded control",font=fonts[4],fill="#b8c9c9")
            draw.text((x,528),action,font=fonts[5],fill="white")
            draw.text((44,670),"Contest practice  /  One continuous notebook process",font=fonts[4],fill="#b8c9c9")
            enc.stdin.write(b.tobytes())
        enc.stdin.close()
        if enc.wait():raise RuntimeError("Encode failed")
    return {"frames":len(cut),"seconds":len(cut)/20,"sha256":sha256(dest.read_bytes()).hexdigest()}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("circuit","report","events","dest"):
        p.add_argument(n,type=Path)
    a=p.parse_args()
    print(json.dumps(movie(a.circuit,json.loads(a.report.read_bytes()),json.loads(a.events.read_bytes()),a.dest),indent=2))
