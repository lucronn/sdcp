"""Mark the exact thumbnail samples used to locate the playfield on a real first picture."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE=Path(__file__).resolve().parent


def render(source, kit, game, output):
    sys.path[:0]=[str(source),str(kit)]
    from agent import game_thumbnail
    from corridor import scene_bounds
    packet=json.loads((game/"pictures.json").read_bytes())[0]
    key=packet["image"]
    jpeg=(game/"pictures"/(key+".jpg")).read_bytes()
    assert sha256(jpeg).hexdigest()==key
    pic=game_thumbnail(jpeg,480).convert("RGB")
    w,h=pic.size
    left,top,right,bottom=scene_bounds(pic)
    horizontal=np.zeros((h,w),dtype=bool)
    horizontal[h//4:3*h//4:3,:]=True
    vertical=np.zeros((h,w),dtype=bool)
    vertical[:,left:right:max(1,(right-left)//16)]=True
    font=HERE.parents[1]/"site/fonts/dm-sans.ttf"
    title,heading,body=[ImageFont.truetype(str(font),v) for v in (36,24,20)]
    board=Image.new("RGB",(1040,555),"#13252b")
    draw=ImageDraw.Draw(board)
    draw.text((26,12),"Locating the maze on the first picture",font=title,fill="white")
    draw.text((26,68),"Find the left and right edges",font=heading,fill="#f0f6f4")
    draw.text((534,68),"Find the top and bottom edges",font=heading,fill="#f0f6f4")
    for x,mask,color in ((26,horizontal,(65,205,224)),(534,vertical,(255,190,85))):
        tint=Image.new("RGB",pic.size,color)
        marked=Image.composite(tint,pic,Image.fromarray(mask.astype(np.uint8)*145))
        pen=ImageDraw.Draw(marked)
        if x==26:
            for edge in (left,right-1):pen.line((edge,0,edge,h-1),fill="#70eaf7",width=2)
        else:
            for edge in (top,bottom-1):pen.line((left,edge,right-1,edge),fill="#ffe19d",width=2)
        board.paste(marked,(x,110))
    draw.text((26,490),f"{int(horizontal.sum()):,} sampled pixels",font=body,fill="#87dcdf")
    draw.text((534,490),f"{int(vertical.sum()):,} sampled pixels",font=body,fill="#f3d4a4")
    draw.text((26,523),"Both notebooks checked the same pixels. The revised reader compared them in batches.",font=body,fill="#dde6e8")
    board.save(output,quality=92)
    return {"first_jpeg":key,"thumbnail":[w,h],"bounds":[left,top,right,bottom],
            "horizontal_samples":int(horizontal.sum()),"vertical_samples":int(vertical.sum()),
            "image_sha256":sha256(output.read_bytes()).hexdigest()}


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for path in ("source","kit","game","output"):p.add_argument(path,type=Path)
    a=p.parse_args()
    print(json.dumps(render(a.source,a.kit,a.game,a.output),indent=2))
