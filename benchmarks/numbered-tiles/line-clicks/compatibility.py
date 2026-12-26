"""Replay the exact original keyboard, single-tile mouse and four public-game requests."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys

HERE=Path(__file__).resolve().parent


def run(package,sdk,tiles,stock,parent_ledgers,output):
    sys.path[:0]=[str(sdk),str(package/"installed")]
    suite=run_path(str(HERE.parents[1]/"submission-output/episode-boundaries/rehearse.py"))
    read=suite["read"]
    book=package/"sdcp-contest.ipynb"
    parent=read(HERE/"release.json")["notebook"]
    assert read(parent_ledgers/"stock.json")["trial"]==parent
    assert sha256(book.read_bytes()).hexdigest()==read(HERE/"builds.json")["trial"]["notebook"]
    output.mkdir()
    rows={}
    with suite["server"](package/"installed",sdk,book,output/"listener") as (client,_):
        for family in ("3-tile","3-gap","3-click","4-tile","4-gap"):
            game=tiles/(family+"-trial")/"game"
            assert read(game/"practice.json")["notebook_sha256"]==parent
            _,folder,steps=next(suite["episodes"](game))
            with gzip.open(output/(family+".jsonl.gz"),"wt") as log:
                _,result=suite["play"](client,(folder,steps),log)
            rows[family]=dict(turns=result["turns"],matched=result["matches_live"])
        record={name:(folder,steps) for name,folder,steps in suite["episodes"](stock)}
        for name in ("off_line","blarglike","cavebots","asteroid_capitalist"):
            with gzip.open(parent_ledgers/(name+".jsonl.gz"),"rt") as old:
                expected=[(wire,answer) for _,wire,_,answer in map(json.loads,old)]
            with gzip.open(output/(name+".jsonl.gz"),"wt") as log:
                _,result=suite["play"](client,record[name],log,expected=expected)
            rows[name]=dict(turns=result["turns"],matched=result["matches_fresh"])
    result=dict(parent=parent,trial=sha256(book.read_bytes()).hexdigest(),games=rows)
    (output/"compatibility.json").write_text(json.dumps(result,indent=2)+"\n")
    print(rows)
    assert all(v["matched"]==v["turns"]==149 for v in rows.values())


if __name__=="__main__":
    run(*(Path(s).resolve() for s in sys.argv[1:]))
