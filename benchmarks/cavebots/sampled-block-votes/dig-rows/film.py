"""Play the original July camera with the two actual image-reader traces."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
font = run_path(str(HERE.parent / "film.py"))["font"]


def film(game, ledger, output):
    report = json.loads(ledger.read_bytes())["july"]
    before = report["proofs"]["purchase"]["digs"]
    after = report["proofs"]["dig"]["digs"]
    events = {}
    for left, right in zip(before, after, strict=True):
        assert all(left[k] == right[k] for k in ("frame", "point", "crops", "board"))
        events[left["frame"]] = (left, right)
    photos = {round(time * 20): key for r in json.loads((game / "pictures.json").read_bytes())
              for time, key in r["recent"]}
    turns = {r["frame"]:r for line in (game/"turns.jsonl").read_bytes().splitlines() if (r:=json.loads(line))}
    start = min(events)
    end = start + 249
    assert set(range(start,end + 1)) <= photos.keys()
    output.parent.mkdir(parents=True, exist_ok=True)
    command = ["ffmpeg","-nostdin","-loglevel","error","-n","-f","rawvideo","-pix_fmt","rgb24",
               "-s","1280x720","-r","20","-i","pipe:0","-an","-c:v","libx264","-crf","19",
               "-preset","veryfast","-pix_fmt","yuv420p","-movflags","+faststart",str(output)]
    white, muted, green, amber = "#f0f3ef", "#bac8d0", "#59dab8", "#f6be73"
    title, label, normal, small, large = font(42, True), font(24, True), font(22), font(18),font(52,True)
    totals = [0,0]
    checks = 0
    with subprocess.Popen(command,stdin=subprocess.PIPE) as enc:
        try:
            for frame in range(start,end+1):
                if frame in events:
                    last = frame
                    pair = events[frame]
                    checks += 1
                    for i, row in enumerate(pair):
                        totals[i] += len(row["decodes"])
                canvas = Image.new("RGB",(1280,720),"#101b23")
                d = ImageDraw.Draw(canvas)
                d.text((34,25),"How many times did it open the picture?",font=title,fill=white)
                d.text((35,87),"Cavebots  /  July practice game",font=normal,fill=muted)
                d.text((35,139),f"Original game camera   {frame/20:.2f} s",font=label,fill=white)
                data = (game/"pictures"/(photos[frame]+".jpg")).read_bytes()
                assert sha256(data).hexdigest() == photos[frame]
                with Image.open(BytesIO(data)) as picture:
                    canvas.paste(picture.convert("RGB").resize((704,396),Image.Resampling.LANCZOS),(35,181))
                x,y = pair[0]["point"]
                px,py = 35+round(704*x/960),181+round(396*y/540)
                d.rectangle((px-13,py-13,px+13,py+13),outline=green,width=2)
                d.text((775,139),f"Last dig check   {last/20:.2f} s",font=label,fill=white)
                for i, (name, color) in enumerate((("Previous reader",amber),("Three-block reader",green))):
                    top = 192 + i*126
                    d.text((775,top),name,font=normal,fill=muted)
                    count = len(pair[i]["decodes"])
                    d.text((774,top+26),str(count),font=large,fill=color)
                    d.text((816,top+51),"JPEG read" if count==1 else "JPEG reads",font=normal,fill=white)
                d.line((774,445,1240,445),fill="#43515a")
                action = turns[last]["tool"].replace("_"," ")
                d.text((775,466),"Board survey  ·  "+("needed" if pair[0]["board"] else "unused"),font=normal,fill=white)
                d.text((775,512),"Both players chose  ·  "+action,font=normal,fill=white)
                d.line((35,609,1240,609),fill="#43515a")
                d.text((35,628),f"{checks} dig checks shown     {totals[0]} previous reads  /  {totals[1]} trial reads",
                       font=label,fill=white)
                d.text((35,678),"The outline marks the last checked block. Counts update when the player checks a dig.",
                       font=small,fill=muted)
                enc.stdin.write(canvas.tobytes())
        finally:
            enc.stdin.close()
        if enc.wait():
            raise RuntimeError("Encoding failed")
    return {"first_frame":start,"last_frame":end,"checks":checks,"previous_reads":totals[0],
            "trial_reads":totals[1],"fps":20,"seconds":(end-start+1)/20,"sha256":sha256(output.read_bytes()).hexdigest()}


if __name__ == "__main__":
    print(json.dumps(film(*map(Path,sys.argv[1:])),indent=2))
