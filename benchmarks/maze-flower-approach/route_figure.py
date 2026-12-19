"""Draw both played routes and their shared floor-50 position from the original crops."""
import json
from hashlib import sha256
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent


def render():
    doc = json.loads((HERE / "mac-july.json").read_bytes())
    scene = doc["matching_floor_50_actions"][0]
    joint = doc["reunion"]
    source = HERE / "mac-july/pictures" / (scene["start"]["picture"]+".jpg")
    assert sha256(source.read_bytes()).hexdigest() == scene["start"]["picture"]
    with Image.open(source) as raw:
        original = raw.convert("RGB")
    w,h = original.size
    tile = min(w/30, h/22)
    left,top = (w-30*tile)/2,(h-20*tile)/2
    region = (round(left+5*tile),round(top+6*tile),round(left+13*tile),round(top+15*tile))
    base = original.crop(region).resize((312,351),Image.Resampling.LANCZOS)
    sheet = Image.new("RGB",(674,498),"#17232b")
    draw = ImageDraw.Draw(sheet)
    def label(x,y,t,size,color="white"):
        draw.text((x,y),t,font=ImageFont.load_default(size=size),fill=color)
    label(17,12,"Two opening moves, one July score",25)
    for i,(steps,title,color) in enumerate(((joint["parent_steps"],"Parent   /   Down","#f4cc87"),
                                             (joint["trial_steps"],"Trial   /   Right","#87e2ce"))):
        origin = 16 + 330*i
        sheet.paste(base,(origin,86))
        label(origin,54,title,20)
        def position(cell):
            return (origin + round((left+(cell%30+.5)*tile-region[0])*312/(region[2]-region[0])),
                    86 + round((top+(cell//30+.5)*tile-region[1])*351/(region[3]-region[1])))
        route = [position(step["cell"]) for step in steps]
        draw.line(route,fill=color,width=5,joint="curve")
        x,y=route[-1]
        draw.ellipse((x-10,y-10,x+10,y+10),outline="white",width=3)
    label(16,450,"The players met again after 2.4 game seconds.",20)
    label(16,478,"Both caught the flower and reached floor 51 with five charge.",15,"#cddbdc")
    sheet.save(HERE/"played-routes.png")


if __name__ == "__main__":
    render()
