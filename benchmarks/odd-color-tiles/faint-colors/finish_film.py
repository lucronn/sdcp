"""Show the actual two-point difference and the game's response on the fresh Mac square board."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

import numpy as np
from PIL import Image,ImageDraw,ImageOps
from faint_courses import COLOR
sys.path.insert(0,str(COLOR))
from circle_evidence import read
from film import Camera,DIM,font,HIGHLIGHT,INK,PAPER,panel


def same_turn(root):
    histories=[[json.loads(l) for l in (root/(r+"-square")/"turns.jsonl").read_bytes().splitlines()] for r in ("selected","revised")]
    for i,(left,right) in enumerate(zip(*histories,strict=True)):
        assert left["frame"]==right["frame"]
        if (left["tool"],left["params"])!=(right["tool"],right["params"]):
            assert left["image_sha256"]==right["image_sha256"] and (left["tool"],right["tool"])==("skip","click")
            previous=histories[1][i-1]
            assert previous["image_sha256"]==right["image_sha256"]
            return i,left,right,previous
    raise ValueError("No change on this course")


def explanation(cam,event,installed):
    sys.path.insert(0,str(installed))
    import odd_color
    from agent import square_faces
    assert Path(odd_color.__file__).resolve()==installed/"odd_color.py"
    assert (installed/"odd_color.py").read_bytes()==Path(__file__).with_name("odd_color.py").read_bytes()
    photo=cam.by_hash(event["image_sha256"])
    board=read(photo)
    point=event["params"]
    inside=[i for i,(x,y,rx,ry) in enumerate(board.circles) if ((point["x"]-x)/rx)**2+((point["y"]-y)/ry)**2<1]
    hit,=inside
    rgb=np.asarray(photo)
    observed=[]
    check=odd_color.uniform_interiors
    def trace(pixels,xs,ys,colors,offset):
        ok=check(pixels,xs,ys,colors,offset)
        if ok:
            observed.append((xs,ys,colors.copy(),offset))
        return ok
    with patch.object(odd_color,"uniform_interiors",trace):
        reading=odd_color.read_board(photo,square_faces)
    assert reading and reading.faint and reading.index==hit
    xs,ys,colors,offset=next(v for v in observed if v[0]==reading.xs and v[1]==reading.ys)
    samples=[]
    for (cx,cy),color in zip(((x,y) for y in ys for x in xs),colors,strict=True):
        places=[(cx,cy),(cx-offset,cy),(cx+offset,cy),(cx,cy-offset),(cx,cy+offset)]
        assert all(np.all(rgb[y-3:y+4,x-3:x+4]==color) for x,y in places)
        samples.append({"positions":places,"rgb":color.tolist()})
    peer=next(i for i in range(len(samples)) if i!=hit)
    assert all(samples[i]["rgb"]==samples[peer]["rgb"] for i in range(len(samples)) if i!=hit)
    a,b=(samples[i]["rgb"] for i in (peer,hit))
    assert max(abs(x-y) for x,y in zip(a,b))==2
    page=Image.new("RGB",(1280,720),PAPER)
    draw=ImageDraw.Draw(page)
    draw.text((35,20),"Which circle is different?",font=font(44,True),fill=INK)
    draw.text((36,87),"Paused at the first different decision. Both notebooks received this exact picture.",font=font(22),fill=DIM)
    small=ImageOps.contain(photo,(636,530),Image.Resampling.LANCZOS)
    x,y=(650-small.width)//2+16,155
    page.paste(small,(x,y))
    for px,py in samples[hit]["positions"]:
        ax,ay=x+px*small.width/photo.width,y+py*small.height/photo.height
        draw.ellipse((ax-6,ay-6,ax+6,ay+6),outline="white",width=2)
    for top,caption,color in ((182,"Three circles",a),(305,"One circle",b)):
        draw.rounded_rectangle((695,top,775,top+80),8,fill=tuple(color))
        draw.text((809,top),caption,font=font(25,True),fill=INK)
        draw.text((809,top+40),"RGB   "+"  /  ".join(map(str,color)),font=font(23),fill=DIM)
    draw.text((693,470),"The red channel differs by 2 out of 255.",font=font(24,True),fill=INK)
    draw.text((693,526),"Five samples across the circle agree.",font=font(23),fill=DIM)
    draw.text((693,562),"Two successive observations agree.",font=font(23),fill=DIM)
    return page,samples


def render(root,results,destination,installed):
    cards=json.loads(results.read_bytes())
    cams=[Camera(root/(r+"-square")) for r in ("selected","revised")]
    count,left,right,previous=same_turn(root)
    assert cams[0].seed==cams[1].seed and cards["revised-square"]["hearts_per_unique_picture"].keys()=={"3"}
    end=cards["revised-square"]["checks"][-1]
    assert end["outcome"]=="changed final level without a board" and end["frame"]==right["frame"]
    pause,samples=explanation(cams[1],right,installed)
    def side(frame):
        page=Image.new("RGB",(1280,720),PAPER)
        draw=ImageDraw.Draw(page)
        draw.text((35,12),"One click from the win screen",font=font(43,True),fill=INK)
        draw.text((37,81),"Color Hunter   /   Same seed and starting picture   /   Mac",font=font(22),fill=DIM)
        draw.text((1040,79),f"Game {frame/20:.1f} s",font=font(23,True),fill=INK)
        for i,cam in enumerate(cams):
            x=36+612*i
            panel(page,x,cam,frame,("Selected notebook","Faint-color reader")[i])
            after=frame>=end["post_frame"]
            label=("Level 29" if i==0 else "Level 30   /   You win!!!") if after else " "
            draw.text((x+15,650),label,font=font(24,True),fill=INK)
        return page
    destination.parent.mkdir(exist_ok=True,parents=True)
    frames=0
    with subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1280x720","-r","10","-i","-",
                           "-an","-c:v","libx264","-threads","2","-preset","veryfast","-crf","18","-pix_fmt","yuv420p",
                           "-movflags","+faststart",str(destination)],stdin=subprocess.PIPE) as enc:
        for frame in range(252,right["frame"]+1,2):
            enc.stdin.write(side(frame).tobytes());frames+=1
        still=pause.tobytes()
        for _ in range(50):
            enc.stdin.write(still);frames+=1
        for frame in range(right["frame"],428,2):
            enc.stdin.write(side(frame).tobytes());frames+=1
        final=side(596).tobytes()
        for _ in range(24):
            enc.stdin.write(final);frames+=1
        enc.stdin.close()
        if enc.wait():raise RuntimeError("Video encoding failed")
    return {"sha256":sha256(destination.read_bytes()).hexdigest(),"bytes":destination.stat().st_size,"frames":frames,"fps":10,
            "seconds":frames/10,"unchanged_controls_before":count,"decision_frame":right["frame"],"previous_frame":previous["frame"],"picture":right["image_sha256"],
            "selected":[left["tool"],left["params"]],"revised":[right["tool"],right["params"]],"applied_frame":end["applied_frame"],
            "win_frame":end["post_frame"],"samples":samples}


if __name__=="__main__":
    print(json.dumps(render(*(Path(a).resolve() for a in sys.argv[1:])),indent=2))
