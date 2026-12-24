"""Run each frozen notebook through the organizer in the registered order."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import sys

from stage import CASES, HERE, stage

FRESH = ("easy","hard","wide-easy","wide-hard")
RECORDER = HERE.parents[2] / "unfamiliar-paddle/play.py"


def run_case(case, root, sdk, cache, packages):
    kit = root / ("kit-" + case)
    if not kit.exists():
        stage(case,sdk,kit,cache)
    _, _, day, salt = CASES[case]
    order = ("trial","previous","selected") if case in ("easy","wide-hard") else ("selected","previous","trial")
    if case == "clipped":
        order = ("trial",)
    for role in order:
        target = root / (case + "-" + role)
        if (target/"practice.json").exists() and (target/"pictures.json").exists():
            continue
        package = packages[role]
        source = package/"installed" if (package/"installed").is_dir() else package/"source"
        with target.with_suffix(".log").open("w") as log:
            subprocess.run([sys.executable,str(RECORDER),str(source),str(kit),
                            str(package/"sdcp-contest.ipynb"),str(target),"memory","--day",day,
                            "--seed-salt",salt,"--minutes",".5"],check=True,cwd=kit,stdout=log,stderr=subprocess.STDOUT)
        print(target.name,flush=True)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for field in ("records","sdk","selected","previous","trial"):
        cli.add_argument(field,type=Path)
    cli.add_argument("--cache",type=Path)
    cli.add_argument("--parallel",type=int,default=1)
    cli.add_argument("--cases",choices=CASES,nargs="+",default=FRESH)
    args=cli.parse_args()
    args.records.mkdir(exist_ok=True,parents=True)
    packages={r:getattr(args,r).resolve() for r in ("selected","previous","trial")}
    with ThreadPoolExecutor(max_workers=args.parallel) as pool:
        futures=[pool.submit(run_case,c,args.records.resolve(),args.sdk.resolve(),args.cache,packages) for c in args.cases]
        for future in futures:
            future.result()
