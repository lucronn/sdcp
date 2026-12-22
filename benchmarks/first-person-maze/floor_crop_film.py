"""Render actual bounded crop requests from a winning organizer recording."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

from PIL import Image, ImageDraw, ImageFont

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"moving-lanes/transfer/multiple-frogs"))
from replay import replay


def film(source,kit,game,output):
    sys.path[:0]=[str(source.resolve()),str(kit.resolve())]
    import agent
    original, crop = agent.Agent.step, agent.game_thumbnail_region
    events=[]
    now=None
    def step(self,obs,tools):
        nonlocal now
        now=obs.elapsed_s
        return original(self,obs,tools)
    def observed(jpeg,target,area):
        region=crop(jpeg,target,area)
        if region is not None:
            full=agent.game_thumbnail(jpeg,target[0])
            assert full.crop(area).tobytes()==region.tobytes()
            events.append((now,sha256(jpeg).hexdigest(),target,area))
        return region
    with patch.object(agent.Agent,"step",step),patch.object(agent,"game_thumbnail_region",observed):
        controls=replay(source.resolve(),kit.resolve(),game.resolve())
    assert controls["turns"]==controls["matching"] and len(events)>=6
    selected=[events[round(i*(len(events)-1)/5)] for i in range(6)]
    font=HERE.parents[1]/"site/fonts/dm-sans.ttf"
    title,label,small=[ImageFont.truetype(str(font),n) for n in (35,25,20)]
    args=["ffmpeg","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1080x540",
          "-r","12","-i","-","-an","-c:v","libx264","-threads","2","-crf","18","-pix_fmt","yuv420p","-movflags","+faststart",str(output)]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as enc:
        for seconds,digest,target,area in selected:
            jpeg=(game/"pictures"/(digest+".jpg")).read_bytes()
            assert sha256(jpeg).hexdigest()==digest
            full=agent.game_thumbnail(jpeg,target[0])
            partial=crop(jpeg,target,area)
            assert partial.tobytes()==full.crop(area).tobytes()
            canvas=Image.new("RGB",(1080,540),"#14252b")
            draw=ImageDraw.Draw(canvas)
            draw.text((26,15),"What the maze reader needs to see",font=title,fill="white")
            draw.text((28,77),f"Full thumbnail   {full.width} × {full.height}",font=label,fill="white")
            draw.text((555,77),f"Floor crop   {partial.width} × {partial.height}",font=label,fill="#b1ead2")
            x,y=28,126
            canvas.paste(full,(x,y))
            l,t,r,b=area
            draw.rectangle((x+l-2,y+t-2,x+r+1,y+b+1),outline="#19be8f",width=3)
            width=492;height=round(partial.height*width/partial.width)
            canvas.paste(partial.resize((width,height),Image.Resampling.NEAREST),(555,155))
            draw.text((555,427),f"{partial.width*partial.height:,} of {full.width*full.height:,} pixels returned",font=small,fill="#e2ecee")
            draw.text((28,504),f"Recorded February decision   {seconds:.1f} s",font=small,fill="#ccdcdf")
            payload=canvas.tobytes()
            for _ in range(18):
                enc.stdin.write(payload)
        enc.stdin.close()
        if enc.wait():raise RuntimeError("ffmpeg failed")
    return {"original_decisions":controls,"crop_requests":len(events),"samples":[
        {"seconds":seconds,"jpeg":key,"thumbnail_size":target,"area":area} for seconds,key,target,area in selected],
        "video_bytes":output.stat().st_size,"video_sha256":sha256(output.read_bytes()).hexdigest()}


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("source","kit","game","output"):cli.add_argument(name,type=Path)
    a=cli.parse_args()
    print(json.dumps(film(a.source,a.kit,a.game,a.output),indent=2))
