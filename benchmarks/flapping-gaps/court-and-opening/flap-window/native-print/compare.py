"""Compare all received pictures and controls and recount visible scores from the matched games."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from verify import audit


def camera(folder):
    return {round(t * 20): key for p in json.loads((folder / "pictures.json").read_bytes()) for t, key in p["recent"]}


def actions(folder):
    return {t["frame"]: (t["tool"],t["params"]) for t in map(json.loads,(folder/"turns.jsonl").read_text().splitlines())}


def compare(root, kit, studies=(HERE.parent, HERE)):
    result = audit(root, kit, studies=studies)
    for name, row in result["courses"].items():
        a,b = (root/(name+suffix) for suffix in ("-before","-after"))
        for label, read, count in (("matching_pictures",camera,596),("matching_controls",actions,149)):
            old,new = read(a),read(b)
            assert set(old)==set(new) and len(old)==count
            row[label]=sum(old[t]==new[t] for t in old)
        row["target"]=row["previous"]
        row["passed"]=row["trial"]>=row["previous"]
    result["qualified"]=all(r["passed"] for r in result["courses"].values())
    return result


if __name__=="__main__":
    print(json.dumps(compare(*map(Path,sys.argv[1:])),indent=2))
