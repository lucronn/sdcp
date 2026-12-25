"""Check every actual native crop in the recorded wrong click against a full JPEG decode."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from unittest.mock import patch
from zipfile import ZipFile
from PIL import Image
from freeze_build import HERE, read


def inspect(src, out):
    sys.path.insert(0,str(src))
    import agent
    import button_print as b
    import menu_readback
    cases=read(HERE.parent/"new-panel.json")["cases"]
    case=next(c for c in cases if c["labels"]==["Store Page","Store Page"])
    with ZipFile(HERE.parent/"new-pictures.zip") as z:
        jpeg=z.read(case["camera"]+".jpg")
    assert sha256(jpeg).hexdigest()==case["camera"]
    original=b.label_regions
    measurements=[]
    with Image.open(BytesIO(jpeg)) as image:
        def capture(jpeg,small_size,faces,*,inset=(.08,.18)):
            sx,sy=image.width/small_size[0],image.height/small_size[1]
            rows=[]
            for bounds,gray in zip(faces,original(jpeg,small_size,faces,inset=inset),strict=True):
                x,y,r,bot=bounds
                w,h=r-x,bot-y
                region=[round((x+w*inset[0])*sx),round((y+h*inset[1])*sy),
                        round((r-w*inset[0])*sx),round((bot-h*inset[1])*sy)]
                assert image.crop(region).convert("L").tobytes()==gray.tobytes()
                reading=b.inspect_label(gray)[0]
                rows.append(dict(box=region,face=bounds,size=gray.size,clipped=b.clipped_print(gray),
                                 sha256=sha256(gray.tobytes()).hexdigest(),optical=reading))
                yield gray
            measurements.append(rows)
        assert menu_readback.prepare_readers()
        with patch.object(b,"label_regions",capture):
            point=agent.pictured_mode_start(jpeg,case["requested"])
    assert point is None and len(measurements)==2
    before,after=measurements
    clipped,=[r for r in before if r["clipped"]]
    assert clipped["optical"] is None and len(after)==1 and after[0]["face"]==clipped["face"] and not after[0]["clipped"]
    out.write_text(json.dumps(dict(camera=case["camera"],point=point,before=before,after=after),indent=2)+"\n")


if __name__=="__main__":
    inspect(*(Path(v).resolve() for v in sys.argv[1:]))
