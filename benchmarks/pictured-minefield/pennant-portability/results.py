"""Verify the known-board repair and the separately registered native Linux panel."""

import argparse
import json
from pathlib import Path
import sys

from play import DATES, FRESH

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "pennant"))
from measure import Reader, load, outcome



def score(folder):
    return outcome(folder, Reader(HERE/"readings.json"), study=HERE, schedule=DATES)


def comparisons():
    pins=load(HERE/"frozen.json")
    boards={}
    diagnostic=None
    for letter in DATES:
        folder=HERE/"linux"/letter
        host=load(folder/"host.json")
        assert host["arch"]=="x86_64" and host["board"]==letter
        assert host["workflow"]=="50943183622" and host["attempt"]=="1"
        assert host["commit"]=="b07b53d36a32f36e3ee0e5e3834791ffe5cb7b0d"
        order=("release","trial") if letter in ("j","l") else ("trial","release")
        if letter=="f":
            order=("trial",)
        runs={}
        finished=""
        for role in order:
            path=folder/role
            launch=load(path/"launch.json")
            assert launch["role"]==role and launch["board"]==letter and launch["notebook"]==pins[role]
            assert launch["returncode"]==0 and finished<=launch["started"]<=launch["finished"]
            finished=launch["finished"]
            row=score(path)
            assert row==load(path/"score.json")
            runs[role]=row
        if letter=="f":
            prior=load(HERE.parent/"pennant/linux/f/trial/score.json")
            assert prior["seed"]==runs["trial"]["seed"]
            diagnostic=summarize(prior,runs["trial"])
        else:
            boards[letter]=summarize(runs["release"],runs["trial"])
    qualifies=(diagnostic["valid"] and diagnostic["wins"][1] is not None
        and all(v["valid"] and v["opened"][1]>=v["opened"][0] and
                (v["wins"][0] is None or v["wins"][1] is not None) for v in boards.values())
        and any(v["wins"][0] is None and v["wins"][1] is not None for v in boards.values()))
    return dict(known_f=diagnostic, boards=boards, qualified=qualifies)


def summarize(a,b):
    assert a["seed"]==b["seed"]
    return dict(seed=a["seed"], opened=[a["final_open"],b["final_open"]],
        wins=[a["win_seconds"],b["win_seconds"]], losses=[a["loss_seconds"],b["loss_seconds"]],
        flags=[a["final_flags"],b["final_flags"]], turns=[a["decisions"],b["decisions"]],
        valid=all(s["clean"] and s["unread_pictures"]==0 and s["confirmed"] and s["unproved"]==0 for s in (a,b)))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder",type=Path,nargs="?")
    cli.add_argument("--write",action="store_true")
    args=cli.parse_args()
    report=score(args.folder) if args.folder else comparisons()
    path=args.folder/"score.json" if args.folder else HERE/"results.json"
    if args.write: path.write_text(json.dumps(report,indent=2)+"\n")
    else: assert load(path)==report
    print({k:v for k,v in report.items() if k!="moves"})
