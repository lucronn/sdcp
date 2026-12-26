"""Draw the actor reported by the frozen player on the two original opening frames."""
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import sys

from PIL import Image,ImageDraw

HERE=Path(__file__).resolve().parent


def report(camera,installed,picture):
    sys.path.insert(0,str(installed))
    from agent import component_boxes,game_thumbnail
    from flap_flight import read_flight
    from thrust_flight import field_bounds
    font=run_path(str(HERE.parents[1]/"court-and-opening/film.py"))["font"]
    rows={p["frame"]:p for p in json.loads((camera/"pictures.json").read_bytes())}
    cols=[]
    readings=[]
    anchor=None
    for tick in (8,12):
        p=rows[tick]
        raw=(camera/"pictures"/(p["image"]+".jpg")).read_bytes()
        view=game_thumbnail(raw,320)
        l,t,r,_=field_bounds(view)
        scene=read_flight(view,component_boxes,anchor)
        im=Image.open(BytesIO(raw)).convert("RGB")
        sx,sy=im.width/view.width,im.height/view.height
        d=ImageDraw.Draw(im)
        if tick==8:
            if scene is None: raise ValueError("Missing original actor")
            x,y,w,h=scene[:4]
            anchor=x
            d.rectangle(((l+x-w/2)*sx,(t+y-h/2)*sy,(l+x+w/2)*sx,(t+y+h/2)*sy),outline="#ff5146",width=4)
        else:
            if scene is not None: raise ValueError("The anchored actor was found")
            d.line(((l+anchor)*sx,t*sy,(l+anchor)*sx,.84*im.height),fill="#ff5146",width=3)
        readings.append({"frame":tick,"jpeg":p["image"],"anchor_court_x":anchor,
                         "returned_actor":list(scene[:4]) if scene else None})
        col=im.crop((round((l-2)*sx),round(t*sy)-4,round((r+2)*sx),round(.84*im.height)))
        col.thumbnail((340,462),Image.Resampling.LANCZOS)
        cols.append(col)
    out=Image.new("RGB",(754,574),"#13202c")
    d=ImageDraw.Draw(out)
    for i,(col,caption) in enumerate(zip(cols,("0.40 s   Selected shape","0.60 s   Previous horizontal position"))):
        x=21+376*i
        d.text((x,18),caption,font=font(16,True),fill="white")
        out.paste(col,(x,53))
    d.text((21,524),"The red box enclosed a cloud. The bird fell outside the search area.",font=font(17),fill="white")
    out.save(picture)
    return readings


if __name__=="__main__":
    print(json.dumps(report(*map(Path,sys.argv[1:])),indent=2))
