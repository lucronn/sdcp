"""Replay real pictures through view changes and selected-row fallbacks on the same turn."""
import argparse
from contextlib import nullcontext
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile
from unittest.mock import patch

import numpy as np
from PIL import Image, ImageChops, ImageDraw
from camera import HERE, runtime, save
from compare_boards import module


def original(board, number):
    path=HERE.parent/"vacated"/f"trial-{board}.tar.xz"
    with tarfile.open(path) as source:
        row=json.load(source.extractfile("pictures.json"))[number]
        jpeg=source.extractfile("pictures/"+row["image"]+".jpg").read()
        assert sha256(jpeg).hexdigest()==row["image"]
        return jpeg


def image(data):
    with Image.open(BytesIO(data)) as im:
        return im.convert("RGB")


def encode(im, fmt="JPEG", subsampling=2):
    out=BytesIO()
    im.save(out,fmt,quality=93,subsampling=subsampling)
    return out.getvalue()


def state(p):
    return dict(body=sorted(p.body) if p.body else None,food=p.food,head=p.head,heading=p.heading,
                vacated=p.vacated,moved=p.moved,grid=list(p.grid.edges) if p.grid else None,
                size=list(p.grid.image_size) if p.grid else None)


def compare(previous,candidate,kit,output):
    sys.path[:0]=[str(runtime(candidate)),str(kit)]
    import growing_trail
    import jpeg_rows
    from agent import component_boxes
    old=module(runtime(previous)/"growing_trail.py","boundary_reference")
    keys=("right","down","left","up")
    ref, current=old.TrailPlayer(keys,True),growing_trail.TrailPlayer(keys,True)
    report={}
    def check(name,raw,now,full,disable=False):
        before=current.grid
        with patch.object(current,"observe",wraps=current.observe) as complete:
            with (patch.object(jpeg_rows,"_decoder",return_value=None) if disable else nullcontext()):
                current.observe_picture(raw,component_boxes,now)
        ref.observe(np.asarray(image(raw)),component_boxes,now)
        assert complete.call_count==full and state(ref)==state(current),name
        s=state(current)
        report[name]=dict(source=sha256(raw).hexdigest(),full_reads=full,same_grid=current.grid is before,
                          center_columns=len(current.grid.xs) if current.grid else None,
                          cells=len(s["body"]) if s["body"] else 0,head=s["head"],food=s["food"],
                          dimensions=s["size"],edges=s["grid"],matched_reference=True)
    wide=original("wide",16)
    tall=original("holdout",16)
    check("initial calibration",wide,0,1)
    check("supported wide JPEG",original("wide",17),.2,0)
    check("different dimensions",tall,.4,1)
    assert not report["different dimensions"]["same_grid"]
    moved=image(tall)
    offset=ImageChops.offset(moved,43,27)
    shifted=encode(offset)
    check("shift at same dimensions",shifted,.6,1)
    assert not report["shift at same dimensions"]["same_grid"] and current.grid is not None
    check("shifted JPEG repeated",shifted,.8,0)
    check("PNG",encode(image(shifted),"PNG"),1.,1)
    check("4:4:4 JPEG",encode(image(shifted),subsampling=0),1.2,1)
    check("unavailable decoder",shifted,1.4,1,True)
    assert current.food is not None
    x,y=current.food
    grid=current.grid
    original_image=image(shifted)
    paint=original_image.getpixel((int(grid.xs[x]),int(grid.ys[y])))
    empty=next((i,j) for j in range(len(grid.ys)) for i in range(len(grid.xs))
               if (i,j) not in current.body and (i,j)!=current.food)
    x,y=int(grid.xs[empty[0]]),int(grid.ys[empty[1]])
    ImageDraw.Draw(original_image).rectangle((x-4,y-4,x+4,y+4),fill=paint)
    check("two pictured food cells",encode(original_image),1.6,0)
    assert current.body is None and current.head is None
    save(output,report)
    print("Matched the full reader in",len(report),"view and fallback cases")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("previous","candidate","kit","output"):
        p.add_argument(k,type=lambda s:Path(s).resolve())
    compare(**vars(p.parse_args()))
