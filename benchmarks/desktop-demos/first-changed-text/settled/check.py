"""Recalculate all three readers against dated, bounded camera images."""
import argparse
from collections import defaultdict
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
import math
from pathlib import Path
import sys
from zipfile import ZipFile

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import reader
from verify import recognize
from line_end import changed_line_end
from settled import SettledChange


def check(api=None):
    data=json.loads((HERE/"measurements.json").read_bytes())
    grouped=defaultdict(list)
    with ZipFile(HERE/"camera.zip") as archive:
        @lru_cache(maxsize=16)
        def image(digest):
            pic=Image.open(BytesIO(archive.read(digest+".png"))).convert("RGBA")
            assert sha256(pic.tobytes()).hexdigest()==digest
            return pic
        def read(a,b):
            if b is None:return None
            old,new=image(a[2]),image(b[2])
            before,now=old.tobytes(),new.tobytes()
            tight=reader.changed_bounds(before,now,new.width)
            band=reader.text_band(now,*new.size,tight)
            stroke=reader.moving_end_stroke(before,now,new.width,band,tight)
            x,y,w,h=band
            crop=new.crop((x,y,stroke[1] if stroke else x+w,y+h))
            return recognize(api,crop)
        for case in data["cases"]:
            anchor=last=case["anchor"]
            assert anchor[1]<=case["key_ns"]<case["next_key_ns"]
            width,height=image(anchor[2]).size
            wait=SettledChange(image(anchor[2]).tobytes())
            first=stable=edge=edge_from=None
            for item in case["sequence"]:
                assert case["key_ns"]<item[1]<case["next_key_ns"] and last[0]<item[0] and last[1]<item[1]
                pic=image(item[2])
                assert pic.size==(width,height)
                raw=pic.tobytes()
                if item[2]!=anchor[2] and first is None:
                    first=item
                if stable is None and wait.observe(raw,item[1]) is not None:
                    stable=item
                if last[2]!=item[2] and edge is None and changed_line_end(image(last[2]).tobytes(),raw,width,height):
                    edge_from,edge=last,item
                if item[2]!=last[2]:
                    last=item
            assert (first,edge_from,edge)==(case["first"],case["edge_from"],case["edge"])
            readings=[("edge",edge_from,edge)]
            if case["cohort"]=="original":
                assert stable==case["stable"]
                readings.append(("stable",anchor,stable))
            if api:
                assert read(anchor,first)==case["first_text"]
            first_correct=(case["first_text"] or "").strip().casefold()==case["expected"].casefold()
            for label,before,after in readings:
                text=case[label+"_text"]
                if api:
                    assert read(before,after)==text
                correct=(text or "").strip().casefold()==case["expected"].casefold()
                added=round((after[1]-first[1])/1e6,3) if after else None
                grouped[case["cohort"],case["focal"],label].append((first_correct,correct,added))
    assert len(data["cases"])==184
    for (cohort,focal,label),rows in grouped.items():
        if label=="edge":
            expected=data["summary"][cohort]["focal" if focal else "remaining_keys"]
        else:
            expected=data["summary"]["fixed_wait_original"]["registered" if focal else "remaining_keys_in_same_recordings"]
        delays=sorted(t for _,_,t in rows if t is not None)
        actual={"opportunities":len(rows),"first_exact":sum(a for a,_,_ in rows),
                "settled_exact":sum(b for _,b,_ in rows),"lost_correct":sum(a and not b for a,b,_ in rows),
                "completed":len(delays),"added_p95_ms":delays[math.ceil(len(delays)*.95)-1] if delays else None}
        assert all(expected[k]==v for k,v in actual.items()),(cohort,focal,label,actual)
        print(cohort,"focal" if focal else "remaining",label,actual)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ocr",type=Path)
    args=parser.parse_args()
    if args.ocr:
        import tesserocr
        assert sha256((args.ocr/"eng.traineddata").read_bytes()).hexdigest()=="7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2"
        with tesserocr.PyTessBaseAPI(path=str(args.ocr.resolve()),lang="eng",psm=tesserocr.PSM.SINGLE_BLOCK) as api:
            check(api)
    else:
        check()
