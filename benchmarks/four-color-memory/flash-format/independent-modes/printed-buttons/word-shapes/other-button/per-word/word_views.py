"""Inspect each contrast cut of the original button pixels with the frozen reader."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from PIL import Image, ImageChops, ImageOps


def inspect(source, mac, ubuntu, output):
    sys.path.insert(0,str(source))
    import button_print as reader
    here = Path(__file__).resolve().parent
    out = {}
    for host, photo, receipt in (("Mac",mac,"opening.json"),("Ubuntu",ubuntu,"ubuntu-opening.json")):
        measured = json.loads((here.parent/receipt).read_bytes())
        assert sha256(photo.read_bytes()).hexdigest()==measured["opening"]
        rows = []
        with Image.open(photo) as native:
            for face in measured["faces"]:
                gray = native.crop(face["box"]).convert("L")
                mid = sum(gray.getextrema())//2
                ink = ImageOps.autocontrast(ImageChops.invert(gray) if gray.getpixel((0,0))>mid else gray)
                cuts = []
                for threshold in (100,134,160,179,191):
                    text, words = reader.read_cut(ink,threshold)
                    cuts.append(dict(threshold=threshold,line=text,words=words))
                assert [cut["line"] for cut in cuts] == face["readings"]
                rows.append(dict(box=face["box"],cuts=cuts,
                                 excludes=reader.rules_out_words([c["words"] for c in cuts],measured["requested"].casefold())))
        out[host] = dict(jpeg=measured["opening"],faces=rows)
    output.write_text(json.dumps(out,indent=2)+"\n")


if __name__=="__main__":
    inspect(*(Path(s).resolve() for s in sys.argv[1:]))
