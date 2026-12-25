"""Package just the original delivered pictures and organizer receipts, then verify them."""
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import os
import sys
from tempfile import TemporaryDirectory
import tarfile

HERE=Path(__file__).resolve().parent
BENCH=next(p for p in HERE.parents if p.name=="benchmarks")
FIELDS=("pictures.json","turns.jsonl","camera-requests.jsonl","practice.json","gga_run_details.json","submission.parquet")


def pack(root,output,cases):
    with TemporaryDirectory(dir=output.parent) as tmp:
        groups=Path(tmp)
        for case in cases:
            for role in ("previous","trial"):
                source=root/case/role
                target=groups/case/role
                (target/"pictures").mkdir(parents=True)
                for filename in FIELDS:
                    os.link(source/filename,target/filename)
                for jpeg in (source/"pictures").glob("*.jpg"):
                    os.link(jpeg,target/"pictures"/jpeg.name)
        run_path(str(BENCH/"mixed-practice-roster/evidence.py"))["archive"](groups,output)
    frames={}
    with tarfile.open(output) as archived:
        for case in cases:
            for role in ("previous","trial"):
                prefix=f"{case}/{role}/"
                packets=json.load(archived.extractfile(prefix+"pictures.json"))
                keys={k for row in packets for _,k in row["recent"]}
                for key in keys:
                    assert sha256(archived.extractfile(prefix+"pictures/"+key+".jpg").read()).hexdigest()==key
                for f in FIELDS:
                    assert archived.extractfile(prefix+f).read()==(root/case/role/f).read_bytes()
                frames[prefix]=sum(len(p["recent"]) for p in packets)
    return dict(frames=frames,bytes=output.stat().st_size,sha256=sha256(output.read_bytes()).hexdigest())


if __name__=="__main__":
    print(json.dumps(pack(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve(),sys.argv[3:])))
