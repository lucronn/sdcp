"""Play or check the two notebooks on the same 596 requests from the public starters."""
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
CAVE = HERE.parent/"cavebots/sampled-block-votes"
DATE = "2033-03-05"
SALT = "ring-starters-v1"
RECORDER = "599018002efdc0c9cefba3a83499e164fe36d1ef9f8f8d5bcd13d9abbe031b27"


def pins():
    return [json.loads((p/"package.json").read_bytes())["notebook"] for p in (HERE,CAVE/"dig-rows/nearby")]


def verify(folder, *, books=None, date=DATE, salt=SALT):
    trial, selected=pins() if books is None else books
    report=json.loads((folder/"comparison/comparison.json").read_bytes())
    assert (report["driver_notebook"],report["comparison_notebook"])==(trial,selected)
    card={"date":date,"salt":salt,"driver":trial,"comparison":selected,"status":report["status"],
          "matched":report["matched_prefix"],"first_stop":report["first_stop"]}
    if report["status"]=="matched_observations":
        check=run_path(str(CAVE/"purchase/starters.py"))["check_circuit"]
        card["games"]=check(folder,date,salt,trial,selected)
    return card


def play(folder,harness,kit,trial,selected, *, books=None, date=DATE, salt=SALT):
    assert sha256(harness.read_bytes()).hexdigest()==RECORDER
    assert [sha256(b.read_bytes()).hexdigest() for b in (trial,selected)]==(pins() if books is None else books)
    with folder.with_suffix(".log").open("x") as log:
        subprocess.run([sys.executable,"-B",harness,trial,folder,"--official",kit,"--game","all",
                        "--minutes",".5","--practice-date",date,"--practice-seed-salt",salt,"--hash-frames",
                        "--compare-notebook",selected],cwd=harness.parent,stdout=log,stderr=subprocess.STDOUT,check=True)
    return verify(folder,books=books,date=date,salt=salt)


if __name__=="__main__":
    paths=[Path(s).resolve() for s in sys.argv[1:]]
    print(json.dumps(verify(paths[0]) if len(paths)==1 else play(*paths),indent=2))
