"""Replay the four ordinary organizer games against the selected notebook's verified answers."""
from argparse import ArgumentParser
import gzip
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys

from play import BENCH, HERE, PARENT, read, save

GAMES = ("off_line", "blarglike", "cavebots", "asteroid_capitalist")

def compare(mixed, selected, package, sdk, output, *, release=HERE/"release.json"):
    output.mkdir(parents=True)
    assert read(selected/"results.json")["release_sha256"]==read(PARENT/"release.json")["notebook"]
    sys.path[:0]=[str(sdk),str(package/"installed")]
    suite=run_path(str(BENCH/"submission-output/episode-boundaries/rehearse.py"))
    index={name:(folder,steps) for name,folder,steps in suite["episodes"](mixed)}
    book=package/"sdcp-contest.ipynb"
    pin=read(release)
    assert sha256(book.read_bytes()).hexdigest()==pin["notebook"]
    study={}
    with suite["server"](package/"installed",sdk,book,output/"listener") as (client, _):
        for name in GAMES:
            with gzip.open(selected/f"fresh-{name}.jsonl.gz","rt") as f:
                reference=[(wire,action) for _,wire,_,action in map(json.loads,f)]
            with gzip.open(output/(name+".jsonl.gz"),"wt") as ledger:
                _,stats=suite["play"](client,index[name],ledger,expected=reference)
            study[name]=stats
    result=dict(release=pin["release"],notebook=pin["notebook"],
                games=study,passed=all(v["turns"]==v["matches_fresh"]==149 for v in study.values()))
    save(output/"result.json",result)
    print({k:v["matches_fresh"] for k,v in study.items()})
    return result

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for name in ("mixed_camera","selected_ledgers","package","sdk","output"):
        p.add_argument(name,type=lambda s:Path(s).resolve())
    p.add_argument("--release",type=Path,default=HERE/"release.json")
    a=p.parse_args()
    if not compare(a.mixed_camera,a.selected_ledgers,a.package,a.sdk,a.output,release=a.release)["passed"]:
        raise SystemExit(1)
