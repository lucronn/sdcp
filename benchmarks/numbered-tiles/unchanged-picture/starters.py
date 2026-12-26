"""Compare the current and prior Kaggle-downloaded notebooks on the four standard openings."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
BENCH=HERE.parents[1]
BASE=BENCH/"submission-output/runner-and-fifteen"

def read(p):
    return json.loads(p.read_bytes())

def verify(previous,current):
    if sha256(previous.read_bytes()).hexdigest()!=read(BASE/"archives.json")["files"]["returned-starters.tar.gz"]["sha256"]:
        raise ValueError("Expected the selected release’s Kaggle-returned starter recording")
    sys.path.insert(0,str(BENCH/"submission-output/kaggle-save"))
    from recheck_circuit import read_circuit,compare_circuits,acknowledgments
    previous_book=read(BASE/"kaggle/hosted.json")["returned_sha256"]
    current_book=read(HERE/"kaggle/hosted.json")["returned_sha256"]
    with TemporaryDirectory() as temp:
        circuits=[]
        for book,study,archive,side in ((previous_book,BASE,previous,"previous"),(current_book,HERE,current,"trial")):
            output=Path(temp)/side
            with tarfile.open(archive) as packed: packed.extractall(output,filter="data")
            assert read(output/"current/practice.json")["source_sha256"]==read(study/"package.json")["agent"]
            circuits.append(read_circuit(output/"current",book))
        results=compare_circuits(*circuits)
        for name,row in results.items():
            left,right=(acknowledgments(c[name][0]) for c in circuits)
            assert set(left)==set(right) and all(left[k][0]==right[k][0] for k in left)
            row["due_receipts"]=len(left)
            row["same_receipt_timing"]=sum(left[k]==right[k] for k in left)
            assert row["qualifies"] and row["matching_controls"]==row["matching_pictures"]==149 and len(left)==148
        return {"reference":previous_book,"downloaded":current_book,"games":results}

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous",type=Path);parser.add_argument("current",type=Path)
    print(json.dumps(verify(**vars(parser.parse_args())),indent=2))
