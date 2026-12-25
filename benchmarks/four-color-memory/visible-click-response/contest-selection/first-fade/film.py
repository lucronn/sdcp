"""Show the measured fade and the two live Easy cameras on the same game clock."""
from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
style = run_path(str(HERE.parent / "film.py"))
font, picture = style["font"], style["picture"]
PAPER, INK, GREEN = style["PAPER"], style["INK"], style["GREEN"]


def render(games, output):
    from fresh_trial import labels, read, registered_case
    pins = {"before":read(HERE.parent/"release.json"), "after":read(HERE/"candidate.json")}
    titles = labels() | read(HERE.parents[1]/"headings.json") | read(HERE.parents[2]/"four-sampled-colors/headings.json")
    rows = []
    for role in ("before","after"):
        folder = games / ("delayed-easy-" + role)
        rr = registered_case(folder, "easy", role, titles, pins)
        assert rr["frames"] == 596 and rr["decisions"] == 149 and rr["completed"] is not None
        frames = {round(t*20): k for row in read(folder/"pictures.json") for t,k in row["recent"]}
        delay = read(folder/"delay.json")
        assert frames[10] == frames[9] == delay["delivered_at_10"]
        rows.append((folder, frames, rr))
    assert rows[0][2]["opening"] == rows[1][2]["opening"] and rows[0][2]["seed"] == rows[1][2]["seed"]
    assert rows[0][1][10] == rows[1][1][10]
    output.parent.mkdir(parents=True, exist_ok=True)
    command = ["ffmpeg","-nostdin","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1120x616",
               "-r","40","-i","pipe:0","-an","-c:v","libx264","-crf","18","-pix_fmt","yuv420p","-movflags","+faststart",str(output)]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as encoder:
        intro = Image.new("RGB",(1120,616),PAPER)
        with Image.open(HERE/"first-flash.png") as image:
            intro.paste(image,(0,32))
        d=ImageDraw.Draw(intro)
        d.text((20,533),"Next: two fresh games with the same seed and the same repeated opening frame.",font=font(23),fill=INK)
        frame_bytes=intro.tobytes()
        for _ in range(160):
            encoder.stdin.write(frame_bytes)
        for tick in range(1,597):
            canvas = Image.new("RGB",(1120,616),PAPER)
            d=ImageDraw.Draw(canvas)
            d.text((18,12),"Catching the first flash",font=font(36,True),fill=INK)
            d.text((20,62),f"Easy mode  ·  {tick/20:04.1f} game seconds  ·  2× replay",font=font(20),fill=INK)
            for i,(folder,frames,row) in enumerate(rows):
                x=16+552*i
                d.text((x+3,106),("Previous contest player","Revised screen reader")[i],font=font(24,True),fill=INK)
                canvas.paste(picture(folder/"pictures"/(frames[tick]+".jpg")),(x,148))
                count=sum(r["completed"] and r["last"]<tick for r in row["rounds"])
                clicks=sum(a["tool"]=="click" and a["requested"]<=tick for a in row["actions"])
                d.text((x+3,508),f"{count} completed rounds",font=font(29,True),fill=GREEN if i else INK)
                d.text((x+3,562),f"{clicks} click" + ("" if clicks==1 else "s") + " requested",font=font(20),fill=INK)
            encoder.stdin.write(canvas.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Video encoder failed")
    return {k:rows[i][2]["completed"] for i,k in enumerate(("before","after"))}


if __name__=="__main__":
    import sys
    print(render(*(Path(s).resolve() for s in sys.argv[1:])))
