"""Render the actual one-minute inverted-court cameras, using the same candidate in both."""
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
from PIL import Image, ImageDraw, ImageFont

from courts import HERE,RALLY
common=run_path(str(RALLY/"film.py"))


def run(correct, exchanged, scores, movie):
    measure=json.loads(scores.read_bytes())
    fonts=HERE.parents[3].parent/"site/fonts"
    def font(size,bold=False):
        return ImageFont.truetype(str(fonts/("dm-sans-bold.ttf" if bold else "dm-sans.ttf")),size)
    title,heading,label,small=font(37,True),font(24,True),font(20),font(17)
    paper,ink="#f4f3ec","#18352d"
    players=[]
    for role,folder,x,caption in (("exchanged",exchanged,24,"Instructions say right"),
                                  ("correct",correct,570,"Instructions say left")):
        moves={r["frame"]:r for r in (json.loads(l) for l in (folder/"turns.jsonl").read_bytes().splitlines())}
        players.append((x,caption,folder,common["load"](folder),moves,measure[role]["events"]))
    movie.parent.mkdir(parents=True,exist_ok=True)
    command=["ffmpeg","-nostdin","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24",
             "-s","1120x640","-r","20","-i","pipe:0","-an","-c:v","libx264","-crf","17",
             "-pix_fmt","yuv420p","-movflags","+faststart",str(movie)]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as ff:
        for tick in [*range(1,1197,2),1196]:
            seconds=tick/20
            canvas=Image.new("RGB",(1120,640),paper)
            d=ImageDraw.Draw(canvas)
            d.text((24,14),"Which paddle do the arrow keys move?",font=title,fill=ink)
            d.text((25,69),"Both copies play the same mirrored court. The arrow keys move the left paddle.",font=label,fill=ink)
            d.text((1096,71),f"{seconds:04.1f} s   /   2×",font=small,fill=ink,anchor="ra")
            for x,caption,folder,photos,moves,events in players:
                d.text((x,120),caption,font=heading,fill=ink)
                key=photos[tick]
                path=folder/"pictures"/(key+".jpg")
                assert sha256(path.read_bytes()).hexdigest()==key
                with Image.open(path) as picture:
                    court=picture.convert("RGB").resize((524,371),Image.Resampling.LANCZOS)
                    canvas.paste(court,(x,165))
                d.rectangle((x,164,x+524,536),outline="#a1b1a5",width=1)
                rally,best,misses,last=common["board_state"](events,seconds)
                if last and seconds-last["t"]<1.5:
                    d.text((x+520,129),last["side"].capitalize()+(" returned" if last["kind"]=="return" else " missed"),
                           font=small,fill="#00684c" if last["kind"]=="return" else "#993d27",anchor="ra")
                move=moves.get(tick//4*4,{})
                keys=move.get("params",{}).get("keys",[])
                action=" + ".join(k.replace("Arrow","Arrow ").upper() for k in keys) if keys else "—"
                d.text((x,551),f"Key request   {action}",font=small,fill=ink)
                d.text((x,592),f"Rally  {rally}      Longest  {best}      Misses  {misses}",font=heading,fill=ink)
            ff.stdin.write(canvas.tobytes())
        ff.stdin.close()
        if ff.wait():
            raise RuntimeError("FFmpeg did not finish")


if __name__=="__main__":
    run(*(Path(v).resolve() for v in sys.argv[1:]))
