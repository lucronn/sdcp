"""Read the photographed translation through each frozen reader and show the relevant samples."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[4]


def trace(folder, source, kit):
    sys.path[:0] = [str(source),str(kit)]
    from agent import component_boxes
    from flash_sequence import MenuGrowingPattern, thumbnail, color_distance
    table = json.loads((folder / "pictures.json").read_bytes())
    photos = {round(t*20): k for row in table[:5] for t,k in row["recent"]}
    reader = MenuGrowingPattern(component_boxes, None)
    reader.viewport = table[0]["info"]["width"], table[0]["info"]["height"]
    frames = {}
    for tick in range(1,21):
        blob = (folder / "pictures" / (photos[tick] + ".jpg")).read_bytes()
        assert sha256(blob).hexdigest() == photos[tick]
        values = reader.sample(blob)
        if not reader.idle and values:
            reader.idle = values
            original = reader.pads
        if 9 <= tick <= 20:
            current = thumbnail(blob)
            rgb = current.convert("RGB")
            centers = reader.locate(current)
            measured = []
            for p in centers:
                color = rgb.getpixel(p)
                diffs = [color_distance(color, c) for c in reader.idle]
                i = diffs.index(min(diffs))
                measured.append({"point":p,"color":color,"nearest_idle":reader.idle[i],
                                 "distance":diffs[i],"displacement":[p[0]-original[i][0],p[1]-original[i][1]]})
            frames[tick] = {"image":photos[tick],"measured":measured,"registered":reader.pads,
                            "at_original_positions":reader.pads==original}
    return frames


def run(folder, before, after, kit, destination):
    def read(source):
        return json.loads(subprocess.check_output([sys.executable, __file__, "trace", folder,source,kit]))
    first, second = read(before),read(after)
    target = second["11"]
    assert first["11"]["at_original_positions"] and not target["at_original_positions"]
    assert sorted(p["distance"] for p in target["measured"])[-1] == 14
    assert first["11"]["measured"] == target["measured"]
    (destination / "frame-readings.json").write_text(json.dumps({"before":first,"after":second},indent=2)+"\n")
    base = Image.new("RGB",(1120,465),"#f6f5ef")
    draw = ImageDraw.Draw(base)
    def font(size,bold=False):
        return ImageFont.truetype(str(REPO / "site/fonts" / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")),size)
    draw.text((18,14),"One camera frame between the menu and the first flash",font=font(32,True),fill="#18332e")
    for i,(tick,title) in enumerate(((10,"0.50 s  ·  Menu"),(11,"0.55 s  ·  Board moves"),(12,"0.60 s  ·  First flash"))):
        row=second[str(tick)]
        path=folder/"pictures"/(row["image"]+".jpg")
        with Image.open(path) as frame:
            photo=frame.convert("RGB").resize((350,228),Image.Resampling.LANCZOS)
        left=18+i*367
        draw.text((left,74),title,font=font(21,True),fill="#126649")
        base.paste(photo,(left,115))
    draw.text((19,371),"At 0.55 s all four pads are visible. Three still match their idle colors.",font=font(24,True),fill="#18332e")
    draw.text((20,418),"The green pad has begun to fade. At 0.60 s the camera records its flash.",font=font(21),fill="#425651")
    base.save(destination/"first-flash.png")


if __name__ == "__main__":
    if sys.argv[1]=="trace":
        print(json.dumps(trace(*(Path(s).resolve() for s in sys.argv[2:]))))
    else:
        run(*(Path(s).resolve() for s in sys.argv[1:]))
