"""Show actual adjacent-row equality beside the original public race camera."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]/"odd-color-tiles"))
from film import DIM, INK, LINE, PAPER, font


def render(games, output):
    reports = [json.loads((games/("fresh-"+r)/"practice.json").read_bytes()) for r in ("selected","trial")]
    assert all(r["practice_score"]["value"] == 168 and r["steps"] == 149 for r in reports)
    rowsets = [json.loads((games/("fresh-"+r)/"pictures.json").read_bytes()) for r in ("selected","trial")]
    assert [(r["frame"],r["image"]) for r in rowsets[0]] == [(r["frame"],r["image"]) for r in rowsets[1]]
    rows = [r for r in rowsets[1] if 240 <= r["frame"] < 440]
    output.parent.mkdir(parents=True, exist_ok=True)
    evidence = []
    cmd = ["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1280x720","-r","5","-i","-",
           "-an","-c:v","libx264","-threads","2","-preset","veryfast","-crf","17","-pix_fmt","yuv420p",
           "-movflags","+faststart",str(output)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
        for row in rows:
            data = (games/"fresh-trial/pictures"/(row["image"]+".jpg")).read_bytes()
            assert sha256(data).hexdigest() == row["image"]
            with Image.open(BytesIO(data)) as im:
                photo = im.convert("RGB")
            assert photo.size == (640,640)
            rgb = np.asarray(photo)
            changed = np.r_[True, np.any(rgb[1:] != rgb[:-1], axis=(1,2))]
            latest = np.maximum.accumulate(np.where(changed, np.arange(640), 0))
            y = np.arange(320)
            eligible = (y > 0) & (latest[np.minimum(639,2*y+2)] <= np.maximum(0,2*y-3))
            half = photo.resize((320,320), Image.Resampling.BILINEAR)
            tinted = np.array(half, dtype=np.uint16)
            assert np.array_equal(tinted[eligible], tinted[np.flatnonzero(eligible)-1])
            tinted[eligible] = (2*tinted[eligible] + 3*np.array([13,184,157], dtype=np.uint16))//5
            marked = Image.fromarray(tinted.astype(np.uint8))
            page = Image.new("RGB", (1280,720), PAPER)
            draw = ImageDraw.Draw(page)
            draw.text((40,17), "Which rows did the camera read twice?", font=font(42,True), fill=INK)
            draw.text((42,78), "Off Line  /  Fresh organizer race on Mac", font=font(23), fill=DIM)
            draw.text((1030,78), f"Game {row['seconds']:.1f} s", font=font(23,True), fill=INK)
            for x, label, picture in ((39,"Original game camera",half),(653,"Rows the reader could copy",marked)):
                draw.rounded_rectangle((x,126,x+588,625),radius=14,fill="white",outline=LINE)
                draw.text((x+19,140),label,font=font(25,True),fill=INK)
                page.paste(picture.resize((424,424),Image.Resampling.NEAREST),(x+82,186))
            count=int(eligible.sum())
            draw.text((48,649), "Both notebooks finished with 168 points.",font=font(23),fill=INK)
            draw.rectangle((670,656,688,674),fill="#0db89d")
            draw.text((701,649), f"{count} of 320 rows repeat in this picture.",font=font(23),fill=INK)
            encoder.stdin.write(page.tobytes())
            evidence.append({"frame":row["frame"],"jpeg":row["image"],"eligible_rows":count})
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Video encoding failed")
    return {"sha256":sha256(output.read_bytes()).hexdigest(),"bytes":output.stat().st_size,"fps":5,
            "frames":len(evidence),"seconds":len(evidence)/5,"host":"Mac","frames_shown":evidence}


if __name__ == "__main__":
    print(json.dumps(render(*(Path(arg).resolve() for arg in sys.argv[1:])),indent=2))
