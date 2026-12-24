"""Extract the selected Linux editor pixels and map both actual replies onto its camera."""
from hashlib import sha256
import json
from pathlib import Path

from verify import HERE, previous, read


def export():
    target = previous.SITE / "change-history"
    case, frames = next((c, f) for c, f in previous.editor_fields() if c["word"] == "flint")
    old = next(r for r in read(HERE.parent/"selected-pixel-return/results.json")["editors"]
               if r["field"] == case["word"])
    new = next(r for r in read(HERE/"results.json")["rows"] if r["source"] == "Editor / " + case["word"])
    old_edges = [old["changed"],old["returned"]]
    assert old_edges == new["edges"][:2]
    assert [frames[int(i)-1][0] for i in new["receipt"]["edges"]] == new["edges"]
    assert old["image_bytes"] == new["image_bytes"] == 0
    photos = []
    for number, ns, image in frames:
        key = sha256(image.tobytes()).hexdigest()
        path = target / "frames" / (key+".png")
        path.parent.mkdir(parents=True,exist_ok=True)
        image.save(path)
        photos.append(dict(frame=number,ms=round((ns-frames[0][1])/1e6),image="frames/"+path.name))
    edges = [b["frame"] for a,b in zip(photos,photos[1:])
             if (a["image"] == photos[0]["image"]) != (b["image"] == photos[0]["image"])]
    assert photos[0]["image"] == photos[-1]["image"] and edges == new["edges"]
    result = dict(frames=photos,old=old_edges,new=edges,width=frames[0][2].width,
                  height=frames[0][2].height,receipt_bytes=new["receipt_bytes"],image_bytes=new["image_bytes"])
    (target/"example.json").write_text(json.dumps(result,indent=2)+"\n")


if __name__=="__main__":
    export()
