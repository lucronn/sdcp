"""Show both original four-ring cameras and the first differing control."""
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw
from compare import paired
from film import ACCENT, BG, FAINT, INK, camera, font, footage

HERE = Path(__file__).resolve().parent


@lru_cache(maxsize=100)
def meter(photo):
    with Image.open(photo) as source:
        width, _ = source.size
        counter = source.crop((width - 66, 0, width, 20)).convert("RGB")
    return counter.resize((132, 40), Image.Resampling.NEAREST)


def render(before, after, old_card, new_card, output):
    comparison = paired(before, after, "four")
    change = comparison["first_difference"]
    if not (change and change["same_picture"] and change["before"]["params"] == {"key":"Space"}
            and change["after"]["tool"] == "skip"):
        raise ValueError("The two recorded players did not make the expected different decisions")
    data = [footage(folder, json.loads(path.read_bytes())) for folder, path in ((before, old_card), (after, new_card))]
    for (_, card, _, _), side in zip(data, ("original", "revised"), strict=True):
        verified = comparison[side]
        assert all(card[k] == verified[k] for k in verified)
        assert card["completed"]
    frame = change["frame"]
    end = max(round(row[1]["first_final_s"]*20) for row in data) + 22
    frames = list(range(1, 49)) + list(range(49, end + 1, 2))
    assert all(end <= max(row[2]) for row in data)
    receipt = change["before"]["previous_receipt"]
    assert receipt["ok"] and change["after"]["previous_receipt"]["run_frame"] == receipt["run_frame"]
    output.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1280x720","-r","20","-i","-",
           "-an","-c:v","libx264","-threads","2","-preset","veryfast","-crf","18","-pix_fmt","yuv420p",
           "-movflags","+faststart",str(output)]
    source = []
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
        for n in frames:
            freeze = n == frame
            page = Image.new("RGB",(1280,720),BG)
            pen = ImageDraw.Draw(page)
            pen.text((38,16),"When should the player press Space again?",font=font(40,True),fill=INK)
            phrase = "Move four rings. The shortest solution takes 15 drops."
            if freeze:
                phrase = f"The first Space arrived at {receipt['run_frame']/20:.2f} s. Both cameras still show the ring on its peg."
            elif frame < n <= 48:
                phrase = "The earlier player repeats the key and puts the ring back. The revision waits for the lift."
            elif n > 48:
                phrase = "The game counts every drop, including a ring placed straight back on its peg."
            pen.text((40,78),phrase,font=font(23),fill=FAINT)
            for i,(folder,card,pictures,_) in enumerate(data):
                x = 38 + i*610
                pen.rounded_rectangle((x,128,x+590,646),radius=16,fill="#fbfaf6")
                pen.text((x+16,139),("Earlier player","Waits for the ring to move")[i],font=font(25,True),fill=INK)
                key = pictures[n]
                path = folder / "pictures" / (key + ".jpg")
                pic = camera(path,key)
                pen.rectangle((x+14,188,x+576,556),fill="black")
                page.paste(pic,(x+14+(562-pic.width)//2,188+(367-pic.height)//2))
                if freeze:
                    label = ("Press Space again", "Wait for the lift")[i]
                else:
                    changes = [r for r in card["transfers"] if r["frame"] <= n]
                    returns = [r for r in card["same_peg_returns"] if r["frame"] <= n]
                    done = n >= round(card["first_final_s"]*20)
                    label = (f"Solved in {card['first_final_s']:.1f} s" if done else
                             f"{len(changes)+len(returns)} drops    /    {len(returns)} put back")
                pen.text((x+16,568),label,font=font(26,True),fill=ACCENT if i==1 else INK)
                pen.text((x+17,608),"Game counter",font=font(18),fill=FAINT)
                page.paste(meter(path),(x+151,600))
            speed = "Paused at the first different decision" if freeze else ("Recorded speed" if n < 49 else "2× playback")
            pen.text((40,671),f"Game clock   {n/20:.2f} s",font=font(20,True),fill=INK)
            pen.text((670,671),speed,font=font(20),fill=FAINT)
            repeat = 43 if freeze else 34 if n == frames[-1] else 1
            buf = page.tobytes()
            for _ in range(repeat):
                encoder.stdin.write(buf)
            source.append([n,repeat,data[0][2][n],data[1][2][n]])
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Movie encoding failed")
    return {"width":1280,"height":720,"fps":20,"frames":sum(r[1] for r in source),"sha256":sha256(output.read_bytes()).hexdigest(),
            "frozen_frame":frame,"source_frames":source}


if __name__ == "__main__":
    print(json.dumps(render(*(Path(arg).resolve() for arg in sys.argv[1:])),indent=2))
