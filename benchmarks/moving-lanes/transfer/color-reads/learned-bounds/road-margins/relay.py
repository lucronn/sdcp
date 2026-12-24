"""Compare actual gateway round-trip times only across identical live frames and moves."""
import argparse
import json
from pathlib import Path

import numpy as np


def readings(path):
    rows=[json.loads(line) for line in (path/"turns.jsonl").read_bytes().splitlines()]
    assert [x["frame"] for x in rows]==list(range(4,1800,4))
    assert all(x["relay_ms"]>0 for x in rows)
    return rows


def compare(left,right):
    old,new=readings(left),readings(right)
    for a,b in zip(old,new,strict=True):
        assert all(a[k]==b[k] for k in ("frame","image_sha256","tool","params"))
    result={}
    for role,rows in (("previous",old),("candidate",new)):
        values=[r["relay_ms"] for r in rows]
        result[role]={"turns":len(rows),"first_ms":values[0],"median_ms":float(np.median(values)),
                      "p95_ms":round(float(np.percentile(values,95)),4),"max_ms":max(values),
                      "over_200ms":sum(t>200 for t in values)}
    return result


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("previous","candidate"):cli.add_argument(name,type=Path)
    args=cli.parse_args()
    print(json.dumps(compare(args.previous,args.candidate),indent=2))
