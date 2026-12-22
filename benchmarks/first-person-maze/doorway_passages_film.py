"""Show each crossing at its original cadence, then hold the verified forward frame."""
from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

from distant_step import journal
from survey_review import photo


def clips(probes):
    return [(row,round((row["seconds"]-1.1)*20),round((row["forward_seconds"]+1.65)*20))
            for row in probes if row["clearance_verified"] and row["forward_after_clearance"]][:2]


def render(game, probes, output):
    intervals=clips(probes)
    if not intervals:
        raise ValueError("No photographed advance after a verified doorway step")
    frames=journal(game)[3]
    font=Path(__file__).resolve().parents[2]/"site/fonts/dm-sans.ttf"
    title,heading,body,small=[ImageFont.truetype(str(font),size) for size in (33,27,21,17)]
    width,height=1060,666
    args=["ffmpeg","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{width}x{height}",
          "-r","20","-i","-","-an","-c:v","libx264","-crf","18","-threads","2","-pix_fmt","yuv420p","-movflags","+faststart",output]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as proc:
        for n,(probe,start,end) in enumerate(intervals,1):
            before,after=probe["before"],probe["after"]
            verification=round(probe["forward_seconds"]*20)
            for tick in range(start,end+1):
                page=Image.new("RGB",(width,height),"#132429")
                draw=ImageDraw.Draw(page)
                draw.text((26,15),"Two doorways in the May maze" if len(intervals)==2 else "A doorway in the May maze",
                          font=title,fill="#f0f5ed")
                shown=min(tick,verification)
                held="   ·   Verification frame held" if tick>verification else ""
                draw.text((26,68),f"Doorway {n}   ·   {shown/20:.2f} s"+held,font=body,fill="#b6d4d2")
                if shown in frames:
                    with photo(game,frames[shown]) as original:
                        page.paste(original.crop((200,80,800,680)).resize((532,532),Image.Resampling.LANCZOS),(26,105))
                else:
                    draw.text((64,340),"No picture delivered",font=body,fill="#f3f4ed")
                x0,x1=595,1017
                draw.text((x0,119),"Visible floor across the view",font=heading,fill="#f0f5ed")
                times=(("Before the sideways step",round(probe["seconds"]*20),before,211),
                       ("After the step",round(probe["after_seconds"]*20),after,318))
                for label,at,data,y in times:
                    if tick<at:continue
                    l,r=data["clear_span"]
                    assert 0<=l<r<=600
                    draw.text((x0,y-31),label,font=body,fill="#e3ece6")
                    draw.rectangle((x0,y,x1,y+21),fill="#3c4d52")
                    draw.rectangle((round(x0+(x1-x0)*l/600),y,round(x0+(x1-x0)*r/600),y+21),fill="#8cddbf")
                    mid=(x0+x1)//2
                    draw.line((mid,y-4,mid,y+28),fill="white",width=2)
                    draw.text((mid,y+30),"center",font=small,anchor="ma",fill="#becdc9")
                if tick>=round(probe["after_seconds"]*20):
                    side="Left" if probe["key"]=="d" else "Right"
                    draw.text((x0,410),f"{side} edge shifted {probe['clipped_edge_shift_px']} px",font=heading,fill="#f5cb7c")
                if tick>=verification:
                    draw.text((x0,486),"The player walked forward.",font=body,fill="#edf2eb")
                    draw.text((x0,522),f"The far wall grew by at least {probe['min_center_growth_px']} px",font=small,fill="#bbd0cb")
                    draw.text((x0,548),"in all five central columns.",font=small,fill="#bbd0cb")
                proc.stdin.write(page.tobytes())
        proc.stdin.close()
        if proc.wait():raise RuntimeError("Failed to encode the recorded crossings")
    return sum(end-start+1 for _,start,end in intervals)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("game",type=Path)
    cli.add_argument("game_record",type=Path)
    cli.add_argument("output",type=Path)
    args=cli.parse_args()
    print(render(args.game,json.loads(args.game_record.read_bytes())["sideways"],args.output))
