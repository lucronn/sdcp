"""Show the two participants at the same elapsed time on both registered staircases."""
import json
from PIL import Image, ImageDraw
from figure import HERE, font

canvas=Image.new("RGB",(900,715),"#f4f1e9")
draw=ImageDraw.Draw(canvas)
draw.text((20,12),"0.6 game seconds after the first stair step",font=font(25,True),fill="#172a2c")
for y,day in ((61,"april"),(385,"september")):
    doc=json.loads((HERE/("full-"+day+".json")).read_bytes())
    assert doc["duration_saved_s"]==.2 and doc["same_arrival_board"] and doc["same_arrival_hud"]
    for x,role,title in ((16,"selected","Selected"),(455,"candidate","Trial")):
        crossing=doc["participants"][role]["crossings"][0]
        frame=crossing["start"]+12
        photo=next(p for p in crossing["pictures"] if p["frame"]==frame)
        floor=crossing["floor_to"]-(frame<crossing["arrival"])
        draw.text((x,y),f"{day.title()}   /   {title}   /   Floor {floor}",font=font(19),fill="#172a2c")
        path=HERE/"full"/(day+"-"+role)/"pictures"/(photo["picture"]+".jpg")
        with Image.open(path) as im:
            canvas.paste(im.resize((426,266),Image.Resampling.LANCZOS),(x,y+31))
canvas.save(HERE/"full-stairs.png")
