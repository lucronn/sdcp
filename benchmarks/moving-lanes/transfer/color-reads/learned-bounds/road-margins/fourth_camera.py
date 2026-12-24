"""Measure the same deployed callable on the separately recorded September game."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]/"multiple-frogs"))
from replay import replay


def sample(source, kit, game):
    times=[]
    controls=replay(source,kit,game,decision_times=times)
    assert controls["turns"] == controls["matching"] == 449 == len(times)
    return {"turns":len(times),"total_ms":sum(times)/1e6,"p95_ms":float(np.percentile(times,95))/1e6}


def measure(root,kit,game):
    pairs=[]
    for i in range(4):
        order=["previous","candidate"] if i%2==0 else ["candidate","previous"]
        readings={}
        for role in order:
            readings[role]=json.loads(subprocess.check_output([sys.executable,__file__,root,kit,game,"--single",role]))
        pairs.append({"order":order,"readings":readings})
    medians={role:{key:median(pair["readings"][role][key] for pair in pairs) for key in ["total_ms","p95_ms"]}
             for role in ("previous","candidate")}
    a,b=medians["previous"],medians["candidate"]
    return {"camera":sha256((game/"pictures.json").read_bytes()).hexdigest(),"platform":platform.platform(),
            "notebooks":{role:sha256((root/(role+".ipynb")).read_bytes()).hexdigest() for role in medians},
            **medians,"reduction_pct":round(100*(1-b["total_ms"]/a["total_ms"]),2),
            "qualified":b["total_ms"]<=.85*a["total_ms"] and b["p95_ms"]<=1.05*a["p95_ms"],"pairs":pairs}


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for field in ("root","kit","game"):
        cli.add_argument(field,type=Path)
    cli.add_argument("--single",choices=("previous","candidate"))
    args=cli.parse_args()
    root,kit,game=args.root.resolve(),args.kit.resolve(),args.game.resolve()
    result=sample(root/args.single,kit,game) if args.single else measure(root,kit,game)
    print(json.dumps(result,indent=2))
