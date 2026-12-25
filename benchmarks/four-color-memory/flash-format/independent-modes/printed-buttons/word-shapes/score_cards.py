"""Check both installed readers on exactly the same printed pixels."""
import json
from pathlib import Path
import subprocess
import sys
import os

HERE = Path(__file__).resolve().parent


def compare(source, previous, trial, kit, output):
    cases = json.loads((source/"cases.json").read_bytes())
    outputs = {}
    for name, package in (("previous",previous),("trial",trial)):
        destination = output.with_name(output.stem+"-"+name+".json")
        subprocess.run([sys.executable,HERE.parent/"browser_cards.py",source,"--package",package,"--output",destination],
                       env={**os.environ,"PYTHONPATH":str(kit)},check=True)
        outputs[name] = json.loads(destination.read_bytes())
        destination.unlink()
    result = {}
    for name, answers in outputs.items():
        positive = [row for c,row in zip(cases,answers,strict=True) if c["expected"] is not None]
        negative = [row for c,row in zip(cases,answers,strict=True) if c["expected"] is None]
        result[name] = dict(available=len(positive),found=sum(r["correct"] for r in positive),
                            absent_or_ambiguous=len(negative),withheld=sum(r["point"] is None for r in negative),
                            wrong_choices=sum(not r["correct"] and r["point"] is not None for r in answers))
    rows = [dict(**c,previous=a,trial=b) for c,a,b in zip(cases,outputs["previous"],outputs["trial"],strict=True)]
    output.write_text(json.dumps(dict(summary=result,cases=rows),indent=2)+"\n")
    print(result)


if __name__ == "__main__":
    compare(*(Path(s).resolve() for s in sys.argv[1:]))
