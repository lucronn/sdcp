"""Compare all three registered viewports, including every incomplete delivery."""
from pathlib import Path
import json
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from audit import read,score


def run(earlier,root):
    pins=read(HERE/"pins.json")
    results={}
    for name in ("standard","wide","new"):
        parent=root/"new-previous" if name=="new" else earlier/(name+"-trial")
        a=score(parent,pins["previous"])
        b=score(root/(name+"-trial"),pins["trial"])
        assert a["seed"]==b["seed"] and a["opening"]==b["opening"]
        assert a["viewport"]==b["viewport"]
        target=b["longest"]>=4 and (b["longest"]>=max(7,a["longest"]) if name=="standard" else b["passes"]<a["passes"])
        results[name]=dict(previous=a,trial=b,passed=a["complete"] and b["complete"] and target)
    return results


if __name__=="__main__":
    earlier,root,output=map(Path,sys.argv[1:])
    output.write_text(json.dumps(run(earlier,root),indent=2)+"\n")
