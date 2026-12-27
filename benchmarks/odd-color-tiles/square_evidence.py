"""Independently measure square-game choices directly on the organizer's camera pixels."""
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw


def intervals(mask):
    mask=mask.copy()
    # JPEG shading can leave isolated one- or two-pixel holes inside a piece.
    holes=np.flatnonzero(np.diff(np.r_[False,~mask,False])).reshape(-1,2)
    for a,b in holes:
        if a and b<len(mask) and b-a<=2:
            mask[a:b]=True
    changes = np.flatnonzero(np.diff(np.r_[False, mask, False])).reshape(-1,2)
    return [(int(a),int(b)) for a,b in changes if b-a >= 10]


def square_grid(image):
    # Projections of the common interior color recover both axes even with one missing tile.
    rgb = np.asarray(image,dtype=np.int16)
    small = rgb[::6,::6]
    packed = small[:,:,0].astype(int)*65536 + small[:,:,1].astype(int)*256 + small[:,:,2]
    for key,_ in Counter(packed.flatten().tolist()).most_common(5):
        color = np.array((key//65536, (key//256)%256, key%256))
        mask = np.max(np.abs(rgb-color),axis=2) <= 2
        axes = []
        for dim in (0,1):
            density = mask.sum(axis=dim)
            bands = intervals(density > .42*density.max())
            axes.append(bands)
        xs,ys = axes
        if len(xs) != len(ys) or not 2 <= len(xs) <= 12:
            continue
        widths = [b-a for a,b in xs+ys]
        spacing = [step for bands in (xs,ys) for step in np.diff([(a+b)/2 for a,b in bands])]
        if (min(widths) < max(widths)*.52 or min(spacing) < max(spacing)*.78
                or max(widths) > 1.05*max(spacing)):
            continue
        samples = [(rgb[(a+b)//2-2:(a+b)//2+3,(l+r)//2-2:(l+r)//2+3]).reshape(-1,3)
                   for a,b in ys for l,r in xs]
        if any(np.max(np.ptp(patch,axis=0)) > 4 for patch in samples):
            continue
        colors = np.array([np.median(patch,axis=0) for patch in samples],dtype=int)
        median = np.median(colors,axis=0).astype(int)
        distance = np.max(np.abs(colors-median),axis=1)
        dist = sorted(distance)
        if dist[-2] > 3 or dist[-1] < max(4,dist[-2]*3):
            continue
        return xs,ys,int(np.argmax(distance)),[int(v) for v in median]
    return None


def verify(root, image_dest=None):
    rows = [json.loads(line) for line in (root/"turns.jsonl").read_bytes().splitlines()]
    pictures = json.loads((root/"pictures.json").read_bytes())
    practice = json.loads((root/"practice.json").read_bytes())
    assert len(rows)==len(pictures)==practice["steps"]
    assert [row["image_sha256"] for row in rows] == [row["image"] for row in pictures]
    assert set(row["tool"] for row in rows) <= {"click","skip"}
    for pos in range(1,len(rows)):
        receipt=rows[pos]["previous"]
        assert receipt["ok"] and receipt["tool"]==rows[pos-1]["tool"]
        assert rows[pos-1]["frame"] < receipt["run_frame"] <= rows[pos]["frame"]
    checks, tiles = [], []
    clicks = [i for i,row in enumerate(rows) if row["tool"]=="click"]
    def photo(i):
        digest=rows[i]["image_sha256"]
        data=(root/"pictures"/(digest+".jpg")).read_bytes()
        assert sha256(data).hexdigest()==digest
        return Image.open(BytesIO(data)).convert("RGB")
    for which,i in enumerate(clicks):
        row=rows[i]
        details={"frame":row["frame"],"seconds":row["seconds"],"click":row["params"],"pre_image":row["image_sha256"]}
        grid=square_grid(photo(i))
        if i+1==len(rows):
            details["outcome"]="no receipt"
        elif grid is None:
            details["outcome"]="outside verified grid"
        else:
            xs,ys,unique,peers=grid
            x,y=(row["params"][k] for k in ("x","y"))
            target_y,target_x=divmod(unique,len(xs))
            l,r=xs[target_x]
            top,bottom=ys[target_y]
            details.update({"side":len(xs),"target_box":[l,top,r,bottom],"ordinary_rgb":peers})
            if not (l<=x<r and top<=y<bottom):
                details["outcome"]="incorrect contact"
            else:
                details["outcome"]="target contact, progression unresolved"
                limit=clicks[which+1] if which+1<len(clicks) else len(rows)-1
                for j in range(i+1, min(i+9,limit+1)):
                    after=square_grid(photo(j))
                    if after is not None and (len(after[0])!=len(xs) or after[2]!=unique
                                              or max(abs(a-b) for a,b in zip(after[3],peers))>8):
                        details.update({"outcome":"confirmed new board","post_frame":rows[j]["frame"],
                                        "post_image":rows[j]["image_sha256"]})
                        break
        checks.append(details)
        tiles.append((row,photo(i)))
    tiles.append((rows[-1],photo(len(rows)-1)))
    if image_dest:
        sheet=Image.new("RGB",(640,90*((len(tiles)+1)//2)),(15,18,24))
        draw=ImageDraw.Draw(sheet)
        for z,(row,im) in enumerate(tiles):
            x,y=z%2*320,z//2*90
            draw.text((x+3,y+3),f'{row["seconds"]:.1f}s    {row["tool"]}   {row["params"]}',fill="white")
            # Show the printed round next to the three life indicators.
            if im.height>im.width:
                # The narrow UI draws the counter on the row just above its timer bar.
                width,height=im.size
                source=im.crop((0,round(height*.142),width,round(height*.22)))
            else:
                source=im.crop((im.width//7,0,im.width*6//7,78))
            sheet.paste(source.resize((320,49)),(x,y+24))
        sheet.save(image_dest)
    return {"notebook":practice["notebook_sha256"],"seconds":practice["game_s"],"decisions":len(rows),
            "receipts":len(rows)-1,"unique_decision_jpegs":len(set(row["image_sha256"] for row in rows)),
            "refused":practice["refused"],"dropped":practice["dropped"],
            "outcomes":dict(Counter(record["outcome"] for record in checks)),"checks":checks}


if __name__=="__main__":
    print(json.dumps(verify(Path(sys.argv[1]),Path(sys.argv[2]) if len(sys.argv)>2 else None),indent=2))
