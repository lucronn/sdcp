"""Retain the actual five optical readings on the photographed game buttons."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from PIL import Image, ImageChops, ImageOps


def inspect(package, kit, jpeg, output):
    sys.path[:0]=[str(package/"installed"),str(kit)]
    import button_print as reader
    from agent import component_boxes, game_thumbnail, pictured_mode_start
    data=jpeg.read_bytes()
    small=game_thumbnail(data,320)
    wanted="Open Field Mode"
    faces=[]
    with Image.open(BytesIO(data)) as native:
        sx,sy=native.width/small.width,native.height/small.height
        for left,top,right,bottom in reader.button_faces(small,component_boxes):
            w,h=right-left,bottom-top
            box=(round((left+w*.08)*sx),round((top+h*.18)*sy),round((right-w*.08)*sx),round((bottom-h*.18)*sy))
            gray=native.crop(box).convert("L")
            mid=sum(gray.getextrema())//2
            ink=ImageOps.autocontrast(ImageChops.invert(gray) if gray.getpixel((0,0))>mid else gray)
            readings=[reader.read_letters(ink,cut) for cut in (100,134,160,179,191)]
            if not any(readings):
                continue
            faces.append(dict(box=box, readings=readings, excludes=reader.rules_out_label(readings,wanted.casefold())))
    report=dict(opening=sha256(data).hexdigest(),requested=wanted,point=pictured_mode_start(data,wanted),
                faces=sorted(faces,key=lambda f:f["box"][0]))
    output.write_text(json.dumps(report,indent=2)+"\n")
    return report


if __name__=="__main__":
    print(inspect(*(Path(s).resolve() for s in sys.argv[1:])))
