"""Measure 16 complete rule games from ordinary two-tile openings, without a browser."""
import argparse
import gzip
import json
from math import ceil
from pathlib import Path
import random
from statistics import median
from panel import chooser, continue_game, spawn


def play(role, package, out):
    decide = chooser(package,role)
    out.mkdir(exist_ok=True,parents=True)
    games, costs = [], []
    with gzip.open(out/(role+"-moves.jsonl.gz"),"wt") as stream:
        for seed in range(64001,64017):
            rng=random.Random(seed)
            board=[0]*16
            spawn(board,rng)
            spawn(board,rng)
            start=dict(name=f"opening-{seed}",board=board)
            result, times=continue_game(start,seed,decide,stream,limit=2400,generator=rng)
            games.append(result)
            costs.extend(times)
    report=dict(wins=sum(x["win"] for x in games),points=sum(x["gain"] for x in games),
                median_cpu_ms=median(costs),p95_cpu_ms=sorted(costs)[ceil(len(costs)*.95)-1],
                max_cpu_ms=max(costs),games=games)
    (out/(role+".json")).write_text(json.dumps(report,indent=2)+"\n")
    print({k:v for k,v in report.items() if k!="games"})

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role",choices=("previous","trial"))
    parser.add_argument("package",type=Path)
    parser.add_argument("out",type=Path)
    args=parser.parse_args()
    play(args.role,args.package.resolve(),args.out.resolve())
