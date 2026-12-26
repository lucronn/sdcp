"""Download one complete pair and reproduce its pictured balances, pickups and controls."""
from argparse import ArgumentParser
import json
from pathlib import Path
from runpy import run_path
import tarfile
from audit import score, compare
from flight_pair import BENCH, HERE, SALTS, read


def verify(case,cache,work,kit=None,source=None):
    cache.mkdir(exist_ok=True,parents=True)
    work.mkdir(parents=True)
    if kit is None:
        stage=run_path(str(BENCH/"submission-output/public-roster/hosted-linux/prepare.py"))["stage"]
        root=work/"selected"
        stage(root,notebook_release=read(HERE/"release.json"))
        kit,source=root/"kit",root/"source"
    host="mac" if case=="d" else "ubuntu"
    pins=read(HERE/"archives.json")
    fetch=run_path(str(BENCH/"maze-reserves/visible-charge/last-point/kaggle/records.py"))["require_asset"]
    name=f"{host}-{case}.tar.gz"
    archive=fetch(cache,pins["release"],name,pins["files"])
    live=work/"games"
    with tarfile.open(archive) as tar:
        tar.extractall(live,filter="data")
    results=work/"measurements"
    for role in ("selected","trial"):
        score(live,case,role,kit,source,results/f"{case}-{role}")
    actual=compare(live,case,results)
    if json.loads(json.dumps(actual))!=read(HERE/(case+".json")):
        raise ValueError("The original cameras produced a different measurement")
    print("Reproduced both original flights and the paired scorecard.",flush=True)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("course",choices=SALTS)
    for name in ("cache","new_directory"):
        cli.add_argument(name,type=Path)
    cli.add_argument("--kit",type=Path)
    cli.add_argument("--source",type=Path)
    args=cli.parse_args()
    if bool(args.kit)!=bool(args.source):
        cli.error("--kit and --source must refer to the same staged public release")
    verify(args.course,args.cache.resolve(),args.new_directory.resolve(),
           args.kit.resolve() if args.kit else None,args.source.resolve() if args.source else None)
