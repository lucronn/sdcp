"""Read the gateway's observed request-to-reply times from the two original fresh games."""
import argparse
from math import ceil
import json
from pathlib import Path
from statistics import median
import tarfile


def measure(archive):
    with tarfile.open(archive) as tar:
        trace = [json.loads(line) for line in tar.extractfile("turns.jsonl")]
    if [r["frame"] for r in trace] != list(range(4,1197,4)):
        raise ValueError("Incomplete one-minute gateway trace")
    samples = sorted(r["relay_ms"] for r in trace)
    return {"callbacks":len(samples),"median_ms":median(samples),"p95_ms":samples[ceil(.95*len(samples))-1],
            "maximum_ms":samples[-1],"clicks":sum(r["tool"]=="click" for r in trace)}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ("previous","trial","output"):
        parser.add_argument(key,type=Path)
    args=parser.parse_args()
    args.output.write_text(json.dumps({k:measure(getattr(args,k)) for k in ("previous","trial")},indent=2)+"\n")
