"""Render original wide camera frames beside their actual returned RGB scanlines."""
from argparse import ArgumentParser
from functools import lru_cache
import gzip
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw
from camera import HERE, digest, read, runtime, save

TRAIL=HERE.parent
sys.path.append(str(TRAIL))
from measure_trail import contents
font=run_path(str(TRAIL.parent/"crate-pushing/movie.py"))["label_font"]


def render(candidate,evidence,reference,output,receipt):
    sys.path.insert(0,str(runtime(candidate)))
    from jpeg_rows import covering_intervals, read_bands
    assert digest(candidate/"sdcp-contest.ipynb")==read(HERE/"candidate.json")["notebook"]
    source=TRAIL/"vacated/trial-wide.tar.xz"
    files=contents(source)
    packets=json.loads(files["pictures.json"])
    frames={round(t*20):key for p in packets for t,key in p["recent"]}
    ref=read(reference/"full-reader.json")["wide"]
    g,=ref["maps"].values()
    xs,ys=g["xs"],g["ys"]
    by,bx=g["border_y"],g["border_x"]
    w,h=g["width"],g["height"]
    bands=covering_intervals(ys+by)
    spots=[y for a,b in bands for y in range(a,b)]
    offsets={y:i for i,y in enumerate(spots)}
    checks={sha:actual for _,sha,actual,expected in json.loads(gzip.decompress((evidence/"wide-pixels.json.gz").read_bytes()))
            if actual==expected}
    result=read(evidence/"results.json")["boards"]["wide"]
    assert result["exact"] and source.is_file() and digest(source)==ref["archive"]
    @lru_cache(maxsize=16)
    def panels(key):
        jpeg=files["pictures/"+key+".jpg"]
        assert sha256(jpeg).hexdigest()==key
        with Image.open(BytesIO(jpeg)) as im:
            full=im.convert("RGB")
        partial=read_bands(jpeg,w,h,1,bands)
        assert partial is not None
        raw=np.asarray(partial)
        centers=raw[np.array([offsets[y] for y in ys])[:,None],xs]
        edges=raw[[offsets[y] for y in by],bx]
        assert sha256(edges.tobytes()+centers.tobytes()).hexdigest()==checks[key]
        canvas=np.empty((h,w,3),dtype=np.uint8)
        canvas[:]=(10,19,27)
        # Tint returned rows to make their coverage perceptible at video scale.
        canvas[spots]=np.maximum(raw,np.array([30,91,103],dtype=np.uint8))
        out=Image.fromarray(canvas)
        draw=ImageDraw.Draw(out)
        for row,y in enumerate(ys):
            for col,x in enumerate(xs):
                color=centers[row,col]
                ink=tuple(map(int,color)) if np.max(color)>65 else "#54737a"
                r=4 if np.max(color)>65 else 1
                draw.rectangle((x-r,y-r,x+r,y+r),fill=ink)
        for x,y in zip(bx,by):
            draw.rectangle((x-4,y-4,x+4,y+4),outline="white",width=2)
        panel_size=(480,360)
        return full.resize(panel_size,Image.Resampling.LANCZOS),out.resize(panel_size,Image.Resampling.LANCZOS)
    first=2600
    count=200
    bg,ink,muted="#f4f3ed","#18313a","#475f68"
    fonts={n:font(n,n in (36,24)) for n in (15,17,19,24,36)}
    def label(d,pos,text,n,color=ink):
        d.text(pos,text,font=fonts[n],fill=color)
    output.parent.mkdir(parents=True,exist_ok=True)
    command=["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pixel_format","rgb24",
             "-video_size","1080x660","-framerate","20","-i","-","-an","-c:v","libx264","-crf","18",
             "-preset","veryfast","-pix_fmt","yuv420p","-movflags","+faststart",str(output)]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as movie:
        for tick in range(first,first+count):
            left,right=panels(frames[tick])
            im=Image.new("RGB",(1080,660),bg)
            d=ImageDraw.Draw(im)
            label(d,(30,18),f"Snake reads {len(spots)} of {h} rows",36)
            label(d,(31,74),"Both players receive the same game picture and choose the same moves.",19,muted)
            label(d,(32,121),"Previous reader",24)
            label(d,(557,121),"Selected rows",24)
            im.paste(left,(32,164))
            im.paste(right,(557,164))
            label(d,(32,533),f"Full RGB image    {w*h*3/1e6:.2f} MB",19)
            label(d,(557,533),f"Returned RGB    {len(spots)*w*3/1000:.1f} kB",19)
            label(d,(32,571),f"Game clock   {int(tick/20)//60}:{int(tick/20)%60:02d}",17,muted)
            label(d,(557,571),"Rows highlighted. Cell centers enlarged.",17,muted)
            label(d,(32,620),f"Ten-minute replay on Mac    /    {result['complete_cpu_reduction_pct']:.0f}% less player CPU    /    2,999 matching decisions",19)
            movie.stdin.write(im.tobytes())
        movie.stdin.close()
        if movie.wait():
            raise RuntimeError("Could not encode the comparison")
    save(receipt,dict(source=ref["archive"],start_frame=first,end_frame=first+count-1,frames=count,fps=20,
                      width=1080,height=660,original_size=[w,h],intervals=bands,returned_rows=len(spots),
                      distinct_camera_images=len({frames[i] for i in range(first,first+count)}),
                      original_rgb_bytes=w*h*3,partial_rgb_bytes=w*len(spots)*3,sha256=digest(output)))


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for k in ("candidate","evidence","reference","output","receipt"):
        p.add_argument(k,type=lambda s:Path(s).resolve())
    render(**vars(p.parse_args()))
