"""Make a real-time comparison of the two games from their verified, original cameras."""

from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import subprocess
from PIL import Image, ImageDraw, ImageFont, ImageOps

from verify import HERE, read, report


@lru_cache(maxsize=64)
def photo(path):
    assert sha256(path.read_bytes()).hexdigest() == path.stem
    with Image.open(path) as im:
        return ImageOps.contain(im.convert("RGB"),(664,518),Image.Resampling.LANCZOS)


def film(root, dest):
    results=report(root)["cases"]
    fonts=HERE.parents[2]/"site/fonts"
    title=ImageFont.truetype(str(fonts/"dm-sans-bold.ttf"),38)
    label=ImageFont.truetype(str(fonts/"dm-sans-bold.ttf"),24)
    body=ImageFont.truetype(str(fonts/"dm-sans.ttf"),22)
    notes={"wide":"One round. Select O, then let the computer open as X.",
           "narrow":"A different board size and seed. Play as many rounds as possible as O."}
    cmd=["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1440x810","-r","10",
         "-i","-","-an","-c:v","libx264","-pix_fmt","yuv420p","-crf","18","-preset","fast","-movflags","+faststart",str(dest)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as encoder:
        for case in ("wide","narrow"):
            runs={}
            for role in ("release","trial"):
                name=case+"-"+role
                p=root/name
                by_frame={round(t*20):key for r in read(p/"pictures.json") for t,key in r["recent"]}
                runs[role]=(p,by_frame,results[name])
            last=min(max(r[1]) for r in runs.values())
            for f in range(2,last+1,2):
                canvas=Image.new("RGB",(1440,810),"#101a22")
                draw=ImageDraw.Draw(canvas)
                draw.text((33,16),"Playing as O",font=title,fill="#f4f4ee")
                draw.text((1405,27),f"{f/20:.1f} game seconds",anchor="ra",font=body,fill="#d1d9d9")
                draw.text((34,73),notes[case],font=body,fill="#d1d9d9")
                for i,role in enumerate(("release","trial")):
                    p,frames,stats=runs[role]
                    x=35+i*700
                    name="Previous notebook" if i==0 else "Candidate"
                    draw.text((x,130),name,font=label,fill=("#a3d8d3" if i==0 else "#ffcf89"))
                    draw.rectangle((x,183,x+664,701),fill="#0a1116")
                    frame=photo(p/"pictures"/(frames[f]+".jpg"))
                    canvas.paste(frame,(x+(664-frame.width)//2,183+(518-frame.height)//2))
                    done=[r["outcome"] for r in stats["results"] if r["frame"]<=f]
                    caption=(f"{done.count('win')} wins   ·   {done.count('draw')} draws   ·   {done.count('loss')} losses"
                             if done else "No completed rounds")
                    block=next((m for m in stats["placements"] if m["blocked_immediate_win"]
                                and m["acknowledged_picture_frame"] <= f < m["acknowledged_picture_frame"]+24),None)
                    if block:
                        caption=f"O blocks a winning X move in square {block['cell']}"
                    draw.text((x,728),caption,font=body,fill="#f4f4ee")
                encoder.stdin.write(canvas.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Video encoder failed")


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("root",type=Path)
    cli.add_argument("output",type=Path)
    a=cli.parse_args()
    film(a.root,a.output)
