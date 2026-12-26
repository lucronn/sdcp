"""Reconstruct the Ubuntu cameras and check their photographed score glyphs."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from audit import read,score,split,templates
from audit import frames
from counter import digit


def verify(archive,reference,kit):
    sys.path[:0]=[str(kit),str(HERE.parents[2]/"unfamiliar-paddle")]
    from kaggle_evaluation.core.relay import Client
    refs=templates(reference)
    expected=read(HERE.parent/"players.json")["selected"],read(HERE/"package.json")["notebook"]
    with TemporaryDirectory() as tmp,tarfile.open(archive) as bundle:
        root=Path(tmp)
        bundle.extractall(root,filter="data")
        # Ubuntu draws a broad foot on its numeral 1. Use the transcribed
        # native glyphs to check every subsequent counter on both cameras.
        original=root/"april8-shared-start"
        pictures=frames(original)
        for number,example in read(HERE/"ubuntu-counter.json").items():
            key=pictures[example["frame"]]
            jpg=(original/"pictures"/(key+".jpg")).read_bytes()
            if key!=example["jpeg"] or sha256(jpg).hexdigest()!=key:
                raise ValueError(f"Native reference changed for {number}")
            mask,=digit(jpg)
            refs[int(number)]=mask
        pair=[]
        for role,pin in zip(("selected","shared-start"),expected,strict=True):
            folder=root/("april8-"+role)
            meta=read(folder/"practice.json")
            if (meta["notebook_sha256"],meta["practice_date"],meta["practice_seed_salt"]) != (
                    pin,"2031-04-08","painted-course-april8-v1"):
                raise ValueError(f"Unexpected Ubuntu {role} notebook or course")
            pair.append(score(folder,refs,Client("127.0.0.1").serialize_request))
        a,b=pair
        if a[0]["seed"]!=b[0]["seed"] or a[2].get(1)!=b[2].get(1) or 1 not in a[2]:
            raise ValueError("Initial camera or seed differs")
        return {"archive_sha256":sha256(archive.read_bytes()).hexdigest(),"archive_bytes":archive.stat().st_size,
                "selected":a[0],"shared-start":b[0],"first_different_action":split(a,b)}


if __name__=="__main__":
    print(json.dumps(verify(*map(Path,sys.argv[1:])),indent=2))
