"""Play frozen notebooks on the same independent game through the organizer."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
from run_games import BENCH, game, hosted

CASES = json.loads((HERE/"cases.json").read_bytes())

if __name__ == "__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("records",type=Path)
    cli.add_argument("--cases",nargs="+",choices=CASES,default=list(CASES))
    cli.add_argument("--hosted",action="store_true")
    cli.add_argument("--parallel",type=int,default=1)
    cli.add_argument("--minutes",type=float,choices=(.5,2),default=.5)
    for field in ("sdk","cache","selected","previous","trial"):
        cli.add_argument("--"+field,type=Path)
    a=cli.parse_args()
    root=a.records.resolve()
    if a.hosted:
        case,=a.cases
        roles=CASES[case][4]
        pins={"selected":BENCH/"four-color-memory/one-new-light/selection/release.json",
              "previous":HERE/"release.json","trial":HERE/"candidate.json"}
        hosted(case,root,settings=CASES[case],pins={k:pins[k] for k in roles},minutes=a.minutes)
    else:
        root.mkdir(parents=True,exist_ok=True)
        packages={role:getattr(a,role).resolve() for role in ("selected","previous","trial")}
        with ThreadPoolExecutor(max_workers=a.parallel) as pool:
            jobs=[pool.submit(game,case,root,a.sdk.resolve(),a.cache.resolve(),packages,settings=CASES[case],minutes=a.minutes)
                  for case in a.cases]
            for job in jobs:
                job.result()
