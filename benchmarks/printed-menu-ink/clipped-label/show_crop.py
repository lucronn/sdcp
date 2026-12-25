"""Show the missing letter pixels from the original camera and the fresh panel results."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from PIL import Image,ImageDraw

from freeze_build import HERE,read
from film import page,text,MUTED,GREEN,INK


def frames(evidence):
    trace=read(evidence/"crop-trace.json")
    result=read(evidence/"panels.json")
    with ZipFile(HERE.parent/"new-pictures.zip") as z:
        raw=z.read(trace["camera"]+".jpg")
    assert sha256(raw).hexdigest()==trace["camera"]
    im=Image.open(BytesIO(raw)).convert("RGB")
    case=next(c for c in read(HERE.parent/"new-panel.json")["cases"] if c["camera"]==trace["camera"])
    old,= [r for r in trace["before"] if r["clipped"]]
    new,=trace["after"]
    frame,d=page("Two identical buttons. One wrong click.",'The requested label was “Store Page”. Both buttons said exactly that.')
    for x,b in zip((36,584),case["boxes"],strict=True):
        patch=im.crop(b);frame.paste(patch.resize((492,105),Image.Resampling.LANCZOS),(x,240))
    text(d,(37,455),"The earlier player dropped one label from consideration.",30,True)
    text(d,(37,541),"These are the two controls from the recorded browser picture.",23,color=MUTED)
    yield frame,4
    frame,d=page("The crop ended inside a letter.", "Both strips come from the same button in the same JPEG.")
    for y,label,row in ((140,"First crop",old),(325,"Second crop",new)):
        x0,y0,x1,y1=row["box"]
        patch=im.crop((x0,y0,x1,y1)).convert("L")
        assert sha256(patch.tobytes()).hexdigest()==row["sha256"]
        scale=4
        frame.paste(patch.resize((patch.width*scale,patch.height*scale),Image.Resampling.NEAREST).convert("RGB"),(255,y))
        text(d,(38,y+26),label,27,True)
        text(d,(38,y+74),f"{patch.width} × {patch.height}",22,color=MUTED)
        if row is old:
            d.line((255,y+scale*patch.height,255+scale*patch.width,y+scale*patch.height),fill="#B34D31",width=4)
        else:
            yy=y+(old["box"][3]-y0)*scale
            d.line((255+(old["box"][0]-x0)*scale,yy,255+(old["box"][2]-x0)*scale,yy),fill="#B34D31",width=2)
    text(d,(36,557),"The red line marks the old bottom edge. The second crop includes the ink below it.",22,color=MUTED)
    yield frame,5.5
    frame,d=page("Did the extra pixels change the decision?", "The two frozen notebooks saw the same 120 browser menus.")
    before,after=read(evidence/"previous-panel.json"),read(evidence/"trial-panel.json")
    first=[next(r for r in rows["fresh32"] if r["camera"]==trace["camera"]) for rows in (before,after)]
    assert first[0]["selected"] is not None and first[1]["selected"] is None
    text(d,(36,155),"The duplicate above",27,True)
    text(d,(554,156),"Clicked",31,True)
    text(d,(835,156),"Waited",31,True,GREEN)
    text(d,(36,244),"Wrong clicks across all 120",27,True)
    wrong=[sum(v[role]["wrong"] for v in result.values()) for role in ("previous","trial")]
    text(d,(555,236),str(wrong[0]),39,True);text(d,(840,236),str(wrong[1]),39,True,GREEN)
    for y,field,label in ((341,"found","New targets found"),(430,"withheld","New duplicate or absent targets withheld")):
        text(d,(36,y),label,24,True)
        for x,role in ((554,"previous"),(835,"trial")):
            text(d,(x,y-8),f"{result['next32'][role][field]}/16",34,True,GREEN if role=="trial" else INK)
    text(d,(480,539),"Earlier player",22,color=MUTED);text(d,(791,539),"Revised player",22,color=MUTED)
    yield frame,5.5


def render(evidence,dest):
    with TemporaryDirectory() as tmp:
        root=Path(tmp);lines=[];duration=0
        for i,(im,seconds) in enumerate(frames(evidence)):
            im.save(root/f"{i}.png");duration+=seconds
            lines.extend([f"file '{i}.png'",f"duration {seconds}"])
        lines.append(f"file '{i}.png'");(root/"frames.txt").write_text("\n".join(lines)+"\n")
        dest.parent.mkdir(parents=True,exist_ok=True)
        subprocess.run(["ffmpeg","-loglevel","error","-y","-f","concat","-safe","0","-i","frames.txt",
                        "-vf","fps=20,format=yuv420p","-c:v","libx264","-threads","2","-crf","18",
                        "-t",str(duration),"-movflags","+faststart",dest],cwd=root,check=True)


if __name__=="__main__":
    render(*(Path(s).resolve() for s in sys.argv[1:]))
