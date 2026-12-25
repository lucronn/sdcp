"""Score the frozen notebook against the evaluator's independent menu boxes."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile
from build import HERE, OPTICS, PARENT, read

PANELS = {
    "known32": (OPTICS.parent/"fresh-panel.json", OPTICS.parent/"fresh-pictures.zip"),
    "known24": (OPTICS/"fresh-panel.json", OPTICS/"fresh-pictures.zip"),
    "fresh32": (HERE/"new-panel.json", HERE/"new-pictures.zip"),
}


def panels(clipped):
    if not clipped:
        return PANELS
    crop = HERE/"clipped-label"
    return {**PANELS, "next32": (crop/"panel.json", crop/"pictures.zip")}


def decisions(source, book, clipped=False):
    sys.path.insert(0,str(source))
    import agent
    import menu_readback
    cells = read(book)["cells"]
    for cell in cells:
        header, _, body = "".join(cell["source"]).partition("\n")
        if header.startswith("%%writefile "):
            assert (source/header.split()[1]).read_text() == body
    if not menu_readback.prepare_readers():
        raise RuntimeError("Native English reader did not start")
    data={}
    for name,(record,photos) in panels(clipped).items():
        rows=[]
        with ZipFile(photos) as z:
            for item in read(record)["cases"]:
                jpeg=z.read(item["camera"]+".jpg")
                assert sha256(jpeg).hexdigest()==item["camera"]
                point=agent.pictured_mode_start(jpeg,item["requested"])
                selected=None
                if point is not None:
                    x,y=[v*size for v,size in zip(point,item["size"],strict=True)]
                    hit=[i for i,(l,t,r,b) in enumerate(item["boxes"]) if l<=x<r and t<=y<b]
                    selected=hit[0] if len(hit)==1 else "outside"
                rows.append(dict(camera=item["camera"],requested=item["requested"],expected=item["expected"],
                                 point=point,selected=selected,correct=selected==item["expected"]))
        data[name]=rows
    return data


def compare(previous,candidate,out,clipped=False):
    roles={}
    parent, trial = (HERE, HERE/"clipped-label") if clipped else (PARENT, HERE)
    for role,package,pin in (("previous",previous,parent),("trial",candidate,trial)):
        book=package/"sdcp-contest.ipynb"
        source=package/("installed" if (package/"installed").is_dir() else "source")
        assert sha256(book.read_bytes()).hexdigest()==read(pin/"candidate.json")["notebook"]
        output=out/(role+"-panel.json")
        subprocess.run([sys.executable, __file__, "read", source, book, output, *(["--clipped"] if clipped else [])],check=True)
        roles[role]=read(output)
    counts={}
    for name in panels(clipped):
        before,after=(roles[role][name] for role in roles)
        assert [(r["camera"],r["expected"]) for r in before]==[(r["camera"],r["expected"]) for r in after]
        totals={}
        for role in roles:
            rows=roles[role][name]
            totals[role]=dict(available=sum(r["expected"] is not None for r in rows),
                              found=sum(r["expected"] is not None and r["correct"] for r in rows),
                              withheld=sum(r["expected"] is None and r["correct"] for r in rows),
                              wrong=sum(r["selected"] is not None and not r["correct"] for r in rows))
        counts[name]=dict(totals, gained=[a["requested"] for b,a in zip(before,after) if a["correct"] and not b["correct"]],
                          lost=[a["requested"] for b,a in zip(before,after) if b["correct"] and not a["correct"]])
    (out/"panels.json").write_text(json.dumps(counts,indent=2)+"\n")
    print(counts,flush=True)


if __name__=="__main__":
    clipped = sys.argv[-1]=="--clipped"
    if clipped:
        sys.argv.pop()
    if sys.argv[1]=="read":
        source,book,out=map(Path,sys.argv[2:])
        out.write_text(json.dumps(decisions(source,book,clipped),indent=2)+"\n")
    elif sys.argv[1]=="compare":
        compare(*(Path(p).resolve() for p in sys.argv[2:]),clipped=clipped)
