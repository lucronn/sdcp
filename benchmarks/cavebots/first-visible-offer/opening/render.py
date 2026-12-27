"""Show the two photographed tiles and corresponding recorded clicks on the original April clock."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from film import font


def brackets(draw, cx, cy, radius, color, width=3):
    for dx in (-1, 1):
        for dy in (-1, 1):
            x, y = cx + radius * dx, cy + radius * dy
            draw.line([(x-dx*10,y),(x,y),(x,y-dy*10)], fill=color, width=width)


def render(pictures, trace, destination):
    ledger = json.loads(trace.read_bytes())
    rows = [(ledger[r]["pictured_tiles"]) for r in ("selected", "trial")]
    names = ["Scheduled purchase", "Early purchase"]
    ink, muted, near, chosen = "#EDF2F6", "#B7C6CA", "#FFD286", "#87ECCB"
    crop = (175, 270, 925, 770)
    width, height = 593, 395
    heading, label, text = font(38, True), font(24, True), font(20)
    args = ["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1280x720","-r","20",
            "-i","-","-an","-c:v","libx264","-preset","fast","-crf","18","-pix_fmt","yuv420p",
            "-movflags","+faststart",str(destination)]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as encoder:
        for a, b in zip(*rows, strict=True):
            frame = a["frame"]
            assert frame == b["frame"]
            canvas = Image.new("RGB",(1280,720),"#11191A")
            d = ImageDraw.Draw(canvas)
            d.text((34,20),"Same iron dig. Different next block.",font=heading,fill=ink)
            d.text((35,76),"Cavebots   /   Same April starting map",font=text,fill=muted)
            d.text((1246,48),f"{frame/20:.1f} s",font=label,fill=near,anchor="rm")
            for i,(role,row) in enumerate(zip(("selected","trial"),(a,b))):
                x,y = 34 + 621*i, 154
                d.text((x,114),names[i],font=label,fill=ink)
                source=pictures/f"{role}-game-{frame}.jpg"
                assert sha256(source.read_bytes()).hexdigest()==row["photo"]
                with Image.open(source) as image:
                    assert image.size == (1600,900)
                    canvas.paste(image.crop(crop).resize((width,height),Image.Resampling.LANCZOS),(x,y))
                def screen(px,py):
                    return x+round((px-crop[0])*width/(crop[2]-crop[0])), y+round((py-crop[1])*height/(crop[3]-crop[1]))
                # Gold marks the same tile throughout. Mint marks the chosen patrol on its click.
                near_point=ledger[role]["decision"]["alternatives"][1]["point"]
                cx,cy=screen(*(v*1600/960 for v in near_point))
                brackets(d,cx,cy,22,near)
                decision=ledger[role]["decision"]
                if decision["frame"] <= frame < decision["frame"] + 12:
                    px,py=decision["chosen"]
                    tx,ty=screen(px*1600/960,py*900/540)
                    brackets(d,tx,ty,26,chosen)
                reading=row["tiles"][1]
                caption={"robot":"Robot block", "bonus":"Bonus block", None:"No block identified"}[reading]
                d.text((x,563),"Nearby tile",font=text,fill=muted)
                d.text((x+width,560),caption,font=label,fill=near,anchor="ra")
            d.line((34,608,1246,608),fill="#455858",width=2)
            if frame < 456:
                caption="Both miners dig the same iron. Watch the tile to its left (gold corners)."
            elif frame < 464:
                caption="The early-buy player sees a robot block beside the iron."
            elif frame < 472:
                caption="The selected player sees a bonus there and clicks the upper patrol robot."
            else:
                caption="The early-buy player identifies the nearer patrol robot and clicks it."
            d.text((34,625),caption,font=text,fill=ink)
            d.text((34,678),"Original game pictures  /  Mint corners mark the first different robot clicks",font=font(16),fill=muted)
            pixels=canvas.tobytes()
            for _ in range(10 if frame!=rows[0][-1]["frame"] else 30):
                encoder.stdin.write(pixels)
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Film encoding failed")


if __name__ == "__main__":
    render(*map(Path, sys.argv[1:]))
