"""Check the ordinary participant against spatially ambiguous edits to an original JPEG."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from types import SimpleNamespace

from PIL import Image

HERE=Path(__file__).resolve().parent
sys.path.append(str(HERE.parent))
from circle_evidence import read


def jpeg(image):
    out=BytesIO()
    image.save(out,"JPEG",quality=95,subsampling=0)
    return out.getvalue()


def check(folder,installed):
    sys.path.insert(0,str(installed))
    from agent import UnfamiliarGame
    cams=json.loads((folder/"pictures.json").read_bytes())
    key=cams[-1]["image"]
    raw=(folder/"pictures"/(key+".jpg")).read_bytes()
    assert sha256(raw).hexdigest()==key
    image=Image.open(BytesIO(raw)).convert("RGB")
    observed=read(image)
    assert observed is not None and len(observed.circles)==4
    colors=[tuple(v) for v in observed.colors]
    target,=[i for i,c in enumerate(colors) if colors.count(c)==1]
    peer=next(i for i in range(len(colors)) if i!=target)
    def box(index):
        x,y,rx,ry=observed.circles[index]
        return x-round(rx)-2,y-round(ry)-2,x+round(rx)+3,y+round(ry)+3
    original,ordinary=(image.crop(box(i)) for i in (target,peer))
    assert original.size==ordinary.size
    equal=image.copy()
    equal.paste(ordinary,box(target))
    moved=equal.copy()
    moved.paste(original,box(peer))
    two=image.copy()
    two.paste(original,box(peer))
    block=equal.copy()
    x,y,*_=observed.circles[target]
    center=(x-18,y-18,x+19,y+19)
    block.paste(image.crop(center),center)
    results={}
    for name,data,want in (("archived",raw,target),("moved",jpeg(moved),peer),("equal",jpeg(equal),None),
                           ("two different",jpeg(two),None),("isolated center",jpeg(block),None)):
        agent=UnfamiliarGame()
        calls=[]
        info=cams[0]["info"]
        for frame in (4,8):
            prior={} if frame==4 else {"ok":True,"tool":calls[-1][0],"run_frame":5,"received_frame":5,"frame":8,"error":None}
            obs=SimpleNamespace(frame=frame,elapsed_s=frame/20,info=info,image=data,last_action=prior,
                                held={"keys":[],"buttons":[],"pointer":None})
            calls.append(agent.decide(obs))
        passed=calls[0][0]=="skip"
        if want is None:
            passed=passed and calls[1][0]=="skip"
        else:
            cx,cy,rx,ry=observed.circles[want]
            action,params=calls[1]
            passed=passed and action=="click" and ((params["x"]-cx)/rx)**2+((params["y"]-cy)/ry)**2<1
        results[name]={"image":sha256(data).hexdigest(),"calls":calls,"pass":bool(passed)}
    return {"original":key,"checks":results}


if __name__=="__main__":
    print(json.dumps(check(*(Path(a).resolve() for a in sys.argv[1:])),indent=2))
