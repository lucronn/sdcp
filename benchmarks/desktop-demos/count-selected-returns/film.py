"""Show one original editor recording and the two watches' checked frames."""
from argparse import ArgumentParser
from bisect import bisect_right
from functools import lru_cache
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont
from verify import HERE, previous

INK, GREEN, PAPER, GRAY = "#142b27", "#17634b", "#f6f4ec", "#52605b"
FPS, W, H = 24, 1040, 640


@lru_cache
def font(size, bold=False):
    return ImageFont.truetype(str(previous.SITE / "fonts" / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size)


def render(output, still):
    case, frames = next((c, f) for c, f in previous.editor_fields() if c["word"] == "flint")
    row = next(r for r in json.loads((HERE/"results.json").read_bytes())["rows"] if r["source"] == "Editor / flint")
    initial = next(r for r in json.loads((HERE.parent/"selected-pixel-return/results.json").read_bytes())["editors"]
                   if r["field"] == case["word"])
    edges = row["edges"]
    assert len(edges) == 4 and row["endpoints_equal"] and edges[:2] == [initial["changed"], initial["returned"]]
    stamps = [t for _,t,_ in frames]
    stage = {edges[0]:"Text highlighted", edges[1]:"Original pixels", edges[2]:"Letters changed", edges[3]:"Original pixels"}
    output.parent.mkdir(parents=True,exist_ok=True)
    cmd = ["ffmpeg","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}",
           "-r",str(FPS),"-i","pipe:0","-an","-c:v","libx264","-preset","fast","-crf","18",
           "-pix_fmt","yuv420p","-movflags","+faststart",str(output)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for i in range(10*FPS):
            progress = max(0,min(1,(i/FPS-1)/6.5))
            index = max(0,bisect_right(stamps,stamps[0]+round(progress*(stamps[-1]-stamps[0])))-1)
            frame, stamp, pixels = frames[index]
            count = sum(t<=frame for t in edges)//2
            canvas = Image.new("RGB",(W,H),PAPER)
            d=ImageDraw.Draw(canvas)
            d.text((36,24),"This word changed twice.",font=font(50,True),fill=INK)
            d.text((38,96),"Mousepad on Linux. Both watches saw the same recorded pixels.",font=font(24),fill=GRAY)
            d.rectangle((36,155,W-36,338),fill="white",outline="#c4c9c3",width=1)
            enlarged=pixels.resize((pixels.width*8,pixels.height*8),Image.Resampling.NEAREST)
            canvas.paste(enlarged,((W-enlarged.width)//2,245-enlarged.height//2))
            current=next((stage[e] for e in reversed(edges) if e<=frame),"Original pixels")
            d.text((38,349),f"Camera frame {frame}    {current}",font=font(22),fill=GRAY)
            for x,title in ((38,"Earlier watch"),(540,"New watch")):
                d.text((x,408),title,font=font(26,True),fill=INK)
            old = "1 return · watch ended" if count else "Waiting for first return"
            d.text((38,457),old,font=font(30,True),fill=GRAY)
            d.text((540,457),str(count)+(" return" if count==1 else " returns"),font=font(36,True),fill=GREEN)
            timeline="  →  ".join(str(e) for e in edges if e<=frame)
            d.text((540,515),timeline,font=font(24),fill=GREEN)
            d.line((38,562,W-38,562),fill="#bcc6bf")
            d.text((38,584),"The image is replayed for you. The new watch sent frame numbers and zero image bytes.",
                   font=font(21),fill=INK)
            if i==9*FPS:
                canvas.save(still)
            proc.stdin.write(canvas.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Video encoder failed")


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("output",type=Path)
    cli.add_argument("--still",type=Path,default=HERE/"comparison.png")
    args=cli.parse_args()
    render(args.output,args.still)
