"""Explain a skipped full opening using the frozen player's own measured components."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent.parent))
from audit_camera import pad_boxes, read


def inspect(package, root):
    source = package / "installed"
    sys.path.insert(0,str(source))
    from agent import component_boxes, pictured_mode_start
    from flash_sequence import MenuGrowingPattern, thumbnail
    assert sha256((source/"agent.py").read_bytes()).hexdigest()==read(HERE/"candidate.json")["agent"]
    results = {}
    for role in ("easy","hard"):
        folder = root / f"november-{role}-trial"
        key = read(folder/"pictures.json")[0]["image"]
        jpeg = (folder/"pictures"/(key+".jpg")).read_bytes()
        assert sha256(jpeg).hexdigest()==key
        label = role.title()+" Mode"
        point = pictured_mode_start(jpeg,label)
        candidates = []
        def components(mask):
            boxes = component_boxes(mask)
            area = mask.width*mask.height
            for l,t,r,b in boxes:
                w,h = r-l,b-t
                if .012*area <= w*h <= .22*area and .55 <= w/h <= 1.8:
                    candidates.append([l,t,r,b])
            return boxes
        small = thumbnail(jpeg)
        centers = MenuGrowingPattern(components, None).locate(small)
        with Image.open(BytesIO(jpeg)) as full:
            native = pad_boxes(full)
            dimensions = full.size
        actions = [json.loads(line)["tool"] for line in (folder/"turns.jsonl").read_bytes().splitlines()]
        results[role] = dict(opening=key,native_size=dimensions,pad_boxes=native,small_size=small.size,
                             component_candidates=candidates,accepted_centers=centers,
                             requested=label,reader_point=point,first_action=actions[0],skips=actions.count("skip"))
    return results


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("package",type=Path)
    cli.add_argument("records",type=Path)
    cli.add_argument("--output",type=Path)
    cli.add_argument("--picture",type=Path)
    args=cli.parse_args()
    rows=inspect(args.package,args.records)
    data=json.dumps(rows,indent=2)+"\n"
    if args.picture:
        row=rows["easy"]
        source=args.records/"november-easy-trial/pictures"/(row["opening"]+".jpg")
        with Image.open(source) as photo:
            photo.thumbnail((760,532),Image.Resampling.LANCZOS)
            draw=ImageDraw.Draw(photo)
            sx,sy=photo.width/row["small_size"][0],photo.height/row["small_size"][1]
            for l,t,r,b in row["component_candidates"]:
                draw.rectangle((l*sx,t*sy,r*sx,b*sy),outline="#ffb973",width=3)
            photo.save(args.picture)
    if args.output:
        args.output.write_text(data)
    else:
        print(data)
