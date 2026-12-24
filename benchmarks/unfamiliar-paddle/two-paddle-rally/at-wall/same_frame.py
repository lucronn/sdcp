"""Inspect an original wide-window frame where the first reader withheld both paddles."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFont

HERE=Path(__file__).resolve().parent


def render(source,kit,folder,evidence,destination):
    sys.path[:0]=[str(source),str(kit),str(HERE.parents[1])]
    from paddle import RallyPlayer
    from agent import Agent
    from camera_replay import camera_turns
    from kaggle_evaluation.core.relay import Client
    from gga.protocol import Observation
    from runpy import run_path
    observations=run_path(str(HERE.parent/"audit.py"))["observations"]
    evidence=json.loads(evidence.read_bytes())["wide"]
    target=320
    older,updated=(next(r for r in evidence[k]["rows"] if r["frame"]==target) for k in ("previous","trial"))
    assert "center_errors_px" not in older and "center_errors_px" in updated
    player=Agent()
    sample={}
    for turn,_,fields,tools,_ in camera_turns(folder,299,Client("localhost").serialize_request):
        if turn["frame"]<target:
            player.step(Observation(**fields),tools)
            continue
        assert turn["frame"]==target
        def inspect(frame,event,arg):
            if frame.f_code is not RallyPlayer.picture.__code__:
                return None
            d=frame.f_locals
            if event=="return" and d["jpeg"]==fields["image"]:
                assert len(d["recovered"])==2 and all(d["recovered"])
                guard=d["recovered"][0]
                reader=d["self"].stripes[0]
                sample.update(xs=[(y+.5)*960/d["gray"].height for y in reader.rows],
                              center=(guard.x+.5)*680/d["gray"].width-.5)
            return inspect
        sys.settrace(inspect)
        try:player.step(Observation(**fields),tools)
        finally:sys.settrace(None)
        raw=fields["image"]
        assert sha256(raw).hexdigest()==turn["image_sha256"]
        picture=Image.open(folder/"pictures"/(turn["image_sha256"]+".jpg")).convert("RGB")
        guard=observations(raw,(960,680))["left"][0]
        truth=sum(guard)/2+40
        assert abs(truth-sample["center"])<6
        break
    paper,ink="#f5f3eb","#20332e"
    canvas=Image.new("RGB",(1104,510),paper);d=ImageDraw.Draw(canvas)
    fonts=HERE.parents[3]/"site/fonts"
    def font(sz,bold=False):return ImageFont.truetype(str(fonts/("dm-sans-bold.ttf" if bold else "dm-sans.ttf")),sz)
    d.text((26,16),"One frame, two readings",font=font(35,True),fill=ink)
    d.text((26,72),"Previous reader",font=font(23,True),fill=ink)
    d.text((564,72),"Two strips through the same paddle",font=font(23,True),fill=ink)
    box=(90,488,236,634)
    inset=picture.crop(box).resize((334,334),Image.Resampling.NEAREST)
    court=picture.resize((510,361),Image.Resampling.LANCZOS)
    canvas.paste(court,(26,109))
    d.rectangle((26+box[0]*510/960,109+box[1]*361/680,26+box[2]*510/960,109+box[3]*361/680),outline="#ffb725",width=3)
    canvas.paste(inset,(645,109))
    for x in sample["xs"]:
        x=645+(x-box[0])*334/146
        d.line((x,109+(guard[0]+40-box[1])*334/146,x,109+(guard[1]+40-box[1])*334/146),fill="#ffb725",width=2)
    d.text((26,474),"Original camera at 16.00 game seconds",font=font(18),fill=ink)
    d.text((564,457),f"Measured center {sample['center']:.1f} px  /  Camera center {truth:.1f} px",font=font(18),fill=ink)
    canvas.save(destination)


if __name__=="__main__":
    render(*(Path(v).resolve() for v in sys.argv[1:]))
