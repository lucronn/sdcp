"""Draw the actual board surveys beside the public game's original camera."""
import argparse
import hashlib
from io import BytesIO
import json
from pathlib import Path
import subprocess
from PIL import Image, ImageDraw, ImageFont

FONTS = Path(__file__).resolve().parents[3] / "site/fonts"
BG, TEXT, SOFT = "#101c23", "#f4f5e9", "#b7c4c2"
HIT, MISS = "#3bb7aa", "#ffb052"


def font(size, bold=False):
    return ImageFont.truetype(str(FONTS/("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size)


def film(game, ledger, output):
    record = json.loads(ledger.read_text())
    events = {r["frame"]: r for r in record["surveys"]}
    timeline = {round(t*20): key for row in json.loads((game/"pictures.json").read_text())
                for t,key in row["recent"]}
    first, last = min(events), 300
    output.parent.mkdir(parents=True, exist_ok=True)
    enc = subprocess.Popen(["ffmpeg","-nostdin","-v","error","-n","-f","rawvideo","-pix_fmt","rgb24",
                            "-s","1280x700","-r","20","-i","pipe:0","-an","-c:v","libx264","-crf","20",
                            "-preset","veryfast","-pix_fmt","yuv420p","-movflags","+faststart",str(output)],
                           stdin=subprocess.PIPE)
    heading, label, small, stat, body = font(43,True),font(22,True),font(17),font(40,True),font(21)
    try:
        for tick in range(first,last+1):
            if tick in events:
                event = events[tick]
                missing = set(event["calculated"])
                occupied = set(event["occupied"])
            image = Image.new("RGB",(1280,700),BG)
            d = ImageDraw.Draw(image)
            d.text((34,25),"Does the mine need reading again?",font=heading,fill=TEXT)
            d.text((35,88), "Cavebots   /   January practice map",font=body,fill=SOFT)
            d.text((36,148),f"Game camera   {tick/20:.2f} s",font=label,fill=TEXT)
            d.text((754,148),f"Last board survey   {event['frame']/20:.2f} s",font=label,fill=TEXT)
            data = (game/"pictures"/(timeline[tick]+".jpg")).read_bytes()
            assert hashlib.sha256(data).hexdigest() == timeline[tick]
            with Image.open(BytesIO(data)) as photo:
                image.paste(photo.convert("RGB").resize((688,387),Image.Resampling.LANCZOS),(34,193))
            for i in range(record["blocks_per_survey"]):
                x,y=754+(i%24)*20,197+(i//24)*20
                d.rounded_rectangle((x,y,x+16,y+16),radius=3,fill=MISS if i in missing else HIT)
                if i in occupied:
                    d.ellipse((x+6,y+6,x+10,y+10),fill=BG)
            for x,n,caption,color in ((754,336-len(missing),"readings reused",HIT),
                                       (1000,len(missing),"calculated now",MISS)):
                d.text((x,496),str(n),font=stat,fill=color)
                d.text((x,548),caption,font=body,fill=TEXT)
            d.line((34,603,1246,603),fill="#42525b")
            d.text((35,623),"Each block supplies five colors. If all five match an earlier reading, the player reuses the answer.",font=body,fill=TEXT)
            d.text((35,664),"A dot marks a block the reader classified as occupied. Both notebooks made the same moves.",font=small,fill=SOFT)
            enc.stdin.write(image.tobytes())
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError("Video encoding failed")
    finally:
        if enc.poll() is None:
            enc.kill()
            enc.wait()
    return {"width":1280,"height":700,"fps":20,"first_frame":first,"last_frame":last,
            "duration":(last-first+1)/20,"sha256":hashlib.sha256(output.read_bytes()).hexdigest()}


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("game","ledger","output"): parser.add_argument(name,type=Path)
    print(json.dumps(film(**vars(parser.parse_args())),indent=2))
