"""Render new assessment menus after freezing the notebook. Labels and boxes stay in the evaluator."""
from pathlib import Path
import json
from runpy import run_path
import sys
from zipfile import ZipFile, ZIP_DEFLATED
from build import OPTICS

PAIRS = (
    ("Fold Map","Fold Mat"),("Brush Size","Brush Side"),("Store Page","Stone Page"),("Crop Edge","Copy Edge"),
    ("Trim Clip","Trip Clip"),("Write Note","White Note"),("Label Row","Label Bow"),("Fill Cell","File Cell"),
    ("Track Time","Trace Time"),("Copy Path","Copy Patch"),("Blend Color","Bend Color"),("Move Layer","Move Later"),
    ("Clean Line","Clear Line"),("Print Form","Print From"),("Count Steps","Count Stops"),("Draw Frame","Draw Flame"),
)


def capture(dest, archive, manifest):
    draw = run_path(str(OPTICS/"panel.py"))["capture"]
    cases=[]
    for i in range(32):
        wanted,rival=PAIRS[i%16]
        if i<16:
            labels=(wanted,rival) if i%2==0 else (rival,wanted)
            target=i%2
        elif i<24:
            labels=(wanted,wanted)
            target=None
        else:
            labels=(rival,wanted+"s")
            target=None
        cases.append((wanted,*labels,target))
    draw.__globals__["CASES"]=cases
    draw(dest)
    records=json.loads((dest/"cases.json").read_bytes())
    manifest.write_text(json.dumps({"cases":records},indent=2)+"\n")
    with ZipFile(archive,"w",compression=ZIP_DEFLATED) as output:
        for jpeg in sorted(dest.glob("*.jpg")):
            output.write(jpeg, jpeg.name)


if __name__=="__main__":
    capture(*(Path(v).resolve() for v in sys.argv[1:]))
