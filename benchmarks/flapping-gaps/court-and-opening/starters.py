"""Compare four starter openings played by the current and previous Kaggle downloads."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
BENCH=HERE.parents[1]

def check(previous,current,*,studies=None):
    sys.path.insert(0,str(BENCH/"submission-output/kaggle-save"))
    from recheck_circuit import acknowledgments, compare_circuits,read_circuit
    if studies is None:
        studies=(BENCH/"numbered-tiles/unchanged-picture",HERE)
    books=[json.loads((s/"kaggle/hosted.json").read_bytes())["returned_sha256"] for s in studies]
    circuits=[]
    with TemporaryDirectory() as folder:
        for i,(archive,book) in enumerate(zip((previous,current),books)):
            dest=Path(folder)/str(i)
            with tarfile.open(archive) as tar:tar.extractall(dest,filter="data")
            circuits.append(read_circuit(dest/"current",book))
        result=compare_circuits(*circuits)
        for game,row in result.items():
            left,right=(acknowledgments(c[game][0]) for c in circuits)
            if not (row["qualifies"] and row["matching_controls"]==row["matching_pictures"]==149
                    and set(left)==set(right) and all(left[k][0]==right[k][0] for k in left) and len(left)==148):
                raise ValueError(f"Starter regression in {game}")
            row["receipts_due"]=len(left)
    return {"previous":books[0],"downloaded":books[1],"games":result}

if __name__=="__main__":
    print(json.dumps(check(*(Path(s) for s in sys.argv[1:])),indent=2))
