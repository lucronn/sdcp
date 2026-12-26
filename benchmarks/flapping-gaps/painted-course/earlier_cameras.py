"""Compare the experimental download on every original selected flight camera."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent


def check(records, candidate, kit, output, *, candidate_manifest=None):
    cases=sorted(records.glob("*-after"))+[records/"endurance-new"]
    if len(cases)!=14:
        raise ValueError("Expected thirteen 30-second courses and the 90-second flight")
    pins=json.loads((HERE/"players.json").read_bytes())
    if candidate_manifest is not None:
        pins["candidate"]=json.loads(candidate_manifest.read_bytes())["notebook"]
    if sha256((candidate/"sdcp-contest.ipynb").read_bytes()).hexdigest()!=pins["candidate"]:
        raise ValueError("Wrong experimental notebook")
    totals={}
    for case in cases:
        if json.loads((case/"practice.json").read_bytes())["notebook_sha256"]!=pins["selected"]:
            raise ValueError(f"Wrong archived notebook on {case.name}")
        dest=output/case.name
        subprocess.run([sys.executable,HERE.parents[1]/"unfamiliar-paddle/camera_replay.py",case,
                        candidate/"sdcp-contest.ipynb",dest,"--official",kit,"--practice-source",candidate/"installed"],
                       check=True,stdout=sys.stderr)
        result=json.loads((dest/"comparison.json").read_bytes())
        totals[case.name]={k:result[k] for k in ("status","verified_requests","matching_controls","first_difference")}
    return totals


if __name__=="__main__":
    print(json.dumps(check(*map(Path,sys.argv[1:])),indent=2))
