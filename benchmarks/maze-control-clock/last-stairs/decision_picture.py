"""Draw the two reproduced actions on their shared original January camera picture."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw

from film import font


def draw_picture(source, recording, released, challenger, output):
    sys.path.insert(0, str(source))
    from agent import dungeon_scene, dungeon_routes
    changed = challenger["first_change"]
    if released["first_change"] is not None or released["matched_before_change"] != released["recorded_decisions"]:
        raise ValueError("The released player did not reproduce its reference camera")
    if changed is None or changed["seconds"] < 595:
        raise ValueError("The first different move was outside the deadline window")
    key = changed["picture"]
    path = recording / "decision-pictures" / (key + ".jpg")
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != key:
        raise ValueError("The shared decision picture has changed")
    cells, hud = dungeon_scene(raw)
    player, stairs = cells.index("@"), cells.index(">")
    distance = dungeon_routes("".join(cells).replace("f","#"), player)[stairs][0]
    offsets = {"ArrowLeft":(-1,0),"ArrowRight":(1,0),"ArrowUp":(0,-1),"ArrowDown":(0,1)}
    with Image.open(path) as im:
        photo = im.convert("RGB")
    tile = min(photo.width/30, photo.height/22)
    x0 = (photo.width - tile*30)/2
    y0 = (photo.height - tile*20)/2
    def pixel(i):
        row, col = divmod(i,30)
        return (x0+(col+.5)*tile, y0+(row+.5)*tile)
    x,y = pixel(player)
    sx,sy = pixel(stairs)
    d = ImageDraw.Draw(photo)
    d.rounded_rectangle((sx-tile/2,sy-tile/2,sx+tile/2,sy+tile/2),radius=5,outline="#f9fbfe",width=3)
    choices = [(changed["recorded"],"#ffd178"),(changed["replayed"],"#8de4ba")]
    for (_,params), color in choices:
        dx,dy = offsets[params["key"]]
        endx,endy=x+dx*tile*.94,y+dy*tile*.94
        d.line((x+dx*tile*.32,y+dy*tile*.32,endx,endy),fill=color,width=5)
        d.polygon([(endx,endy),(endx-11*dx-6*dy,endy-11*dy+6*dx),
                   (endx-11*dx+6*dy,endy-11*dy-6*dx)],fill=color)
    width = max(710,abs(sx-x)+200,(abs(sy-y)+140)*2)
    height = width/2
    left = max(0,min(photo.width-width,(x+sx-width)/2))
    top = max(0,min(photo.height-height,(y+sy-height)/2))
    detail = photo.crop((round(left),round(top),round(left+width),round(top+height))).resize((932,466),Image.Resampling.LANCZOS)
    canvas=Image.new("RGB",(996,658),"#101b24")
    d=ImageDraw.Draw(canvas)
    d.text((30,18),f"{600-changed['seconds']:.1f} seconds left · stairs {distance} steps away",font=font(38,True),fill="#edf2f3")
    d.text((32,77),f"Floor {hud['floor']}  ×  {hud['nutrients']} nutrients  =  {hud['score']:,} points",font=font(23),fill="#b9c7cd")
    canvas.paste(detail,(32,123))
    for x,(action, color),label in zip((32,499),choices,("Released player","Clock-aware player"),strict=True):
        d.text((x,606),label+"   "+action[1]["key"].removeprefix("Arrow"),font=font(25,True),fill=color)
    canvas.save(output)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("source","recording","released","challenger","output"):
        cli.add_argument(key,type=Path)
    args=cli.parse_args()
    draw_picture(args.source.resolve(),args.recording,json.loads(args.released.read_bytes()),
                 json.loads(args.challenger.read_bytes()),args.output)
