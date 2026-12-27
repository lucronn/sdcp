"""Make an index of the actual Q pictures for evaluation, independent of either reader."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from PIL import Image,ImageDraw,ImageFont


def sheets(root, destination, cases):
    records={}
    crops={}
    for case in cases:
        for f in sorted((root/case).glob("*/orders.json")):
            for order in json.loads(f.read_bytes()):
                frame=order["frame"]
                path=f.parent/f"order-{frame}.jpg"
                key=sha256(path.read_bytes()).hexdigest()
                row=records.setdefault(key,dict(point=order["point"],games=[]))
                assert row["point"]==order["point"]
                row["games"].append(f"{case}/{f.parent.name}/{frame}")
                if key not in crops:
                    with Image.open(path) as im:
                        x,y=order["point"]; a,b=im.width/960,im.height/540
                        crop=im.crop((round(x*a),round((y+28)*b),round(min(960,x+355)*a),round((y+70)*b)))
                        crops[key]=crop.convert("RGB").resize((535,70),Image.Resampling.LANCZOS)
    destination.mkdir(parents=True,exist_ok=True)
    items=list(records.items())
    for start in range(0,len(items),12):
        batch=items[start:start+12]
        page=Image.new("RGB",(758,82*len(batch)),"#152024");d=ImageDraw.Draw(page)
        for i,(key,row) in enumerate(batch):
            y=82*i
            d.text((6,y+10),row["games"][0],fill="white")
            d.text((6,y+37),key[:12],fill="#A7E3CE")
            page.paste(crops[key],(215,y+5))
        page.save(destination/f"offers-{start}.jpg",quality=95)
    return records


if __name__=="__main__":
    print(json.dumps(sheets(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3:]),indent=2))
