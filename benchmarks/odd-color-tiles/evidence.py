"""Score both players on the first frozen games, including the original organizer outputs."""
from collections import Counter
import json
from pathlib import Path
from runpy import run_path
import sys
import tarfile
from tempfile import TemporaryDirectory

from audit import audit
from circle_evidence import measure
from square_evidence import verify

HERE=Path(__file__).resolve().parent
CASES=("wide","narrow","circles")
ROLES=("selected","trial")


def score(root, *, development=False):
    results={}
    for case in CASES:
        for role in ROLES:
            name=role+"-"+case
            path=root/("development-wide" if name=="trial-wide" and development else name)
            run=audit(path,case,role)
            checks=measure(path) if case=="circles" else verify(path)["checks"]
            assert len(checks)==run["actions"].get("click",0)
            run.update(checks=checks,outcomes=dict(Counter(c["outcome"] for c in checks)))
            results[name]=run
        assert results["selected-"+case]["seed"]==results["trial-"+case]["seed"]
    return results


def pack_mac(root,output):
    expected=score(root,development=True)
    ring=HERE.parent/"ring-stacking"
    sys.path.insert(0,str(ring))
    add=run_path(str(ring/"archives.py"))["add_game"]
    with tarfile.open(output,"x:gz",compresslevel=3) as archive:
        for case in CASES:
            for role in ROLES:
                name=role+"-"+case
                path=root/("development-wide" if name=="trial-wide" else name)
                add(archive,name,path)
    with TemporaryDirectory() as tmp,tarfile.open(output) as archive:
        archive.extractall(tmp,filter="data")
        assert score(Path(tmp))==expected
    return expected


if __name__=="__main__":
    root=Path(sys.argv[1])
    result=score(root) if len(sys.argv)==2 else pack_mac(root,Path(sys.argv[2]))
    print(json.dumps(result,indent=2))
