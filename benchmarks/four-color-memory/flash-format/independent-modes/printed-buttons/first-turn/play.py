"""Compare the two frozen participants with identical native letter features."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from run_games import game,hosted

CASES=json.loads((HERE/"cases.json").read_bytes())


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("records",type=Path)
    cli.add_argument("--cases",nargs="+",choices=CASES,default=list(CASES))
    cli.add_argument("--hosted",action="store_true")
    cli.add_argument("--parallel",type=int,default=1)
    for key in ("sdk","cache","previous","trial"):
        cli.add_argument("--"+key,type=Path)
    a=cli.parse_args()
    root=a.records.resolve()
    if a.hosted:
        case,=a.cases
        hosted(case,root,settings=CASES[case],
               pins={"previous":HERE.parent/"candidate.json","trial":HERE/"candidate.json"})
    else:
        root.mkdir(exist_ok=True,parents=True)
        packages={key:getattr(a,key).resolve() for key in ("previous","trial")}
        with ThreadPoolExecutor(max_workers=a.parallel) as pool:
            jobs=[pool.submit(game,case,root,a.sdk.resolve(),a.cache.resolve(),packages,settings=CASES[case])
                  for case in a.cases]
            for job in jobs:
                job.result()
