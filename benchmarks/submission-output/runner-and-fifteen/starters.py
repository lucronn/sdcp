"""Compare the downloaded combined notebook on the four real public game openings."""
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
OLD=BENCH/"submission-output/kaggle-save/packed-native"


def read(p):
    return json.loads(p.read_bytes())


def compare(previous, current):
    if sha256(previous.read_bytes()).hexdigest()!=read(OLD/"archives.json")["files"]["mac-returned-stock.tar.gz"]["sha256"]:
        raise ValueError("Wrong reference recording")
    gate=run_path(str(BENCH/"submission-output/public-roster/hosted-linux/qualification.py"))
    sys.path.insert(0,str(BENCH/"submission-output/kaggle-save"))
    from recheck_circuit import acknowledgments
    ids=[read(OLD/"hosted.json")["returned_sha256"],read(HERE/"kaggle/hosted.json")["returned_sha256"]]
    sources=[read(OLD/"package.json")["agent"],read(HERE/"package.json")["agent"]]
    with TemporaryDirectory() as tmp:
        rows=[]
        for i,p in enumerate((previous,current)):
            directory=Path(tmp)/str(i)
            with tarfile.open(p) as ar: ar.extractall(directory,filter="data")
            root=directory/"current"
            assert read(root/"practice.json")["source_sha256"]==sources[i]
            rows.append(gate["read_circuit"](root,ids[i]))
        results=gate["compare_circuits"](*rows)
        for name,r in results.items():
            assert r["qualifies"] and r["matching_controls"]==r["matching_pictures"]==149
            old,new=(acknowledgments(data[name][0]) for data in rows)
            assert len(new)==len(old)==148 and all(new[k][0]==v[0] for k,v in old.items())
            r["due_receipts"]=len(new)
            r["same_receipt_timing"]=sum(new[k]==v for k,v in old.items())
    return {"reference":ids[0],"downloaded":ids[1],"games":results}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("previous",type=Path);p.add_argument("current",type=Path)
    a=p.parse_args();print(json.dumps(compare(a.previous,a.current),indent=2))
