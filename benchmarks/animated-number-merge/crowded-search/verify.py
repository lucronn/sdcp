"""Reconcile each move, spawn, score and outcome from the two continuation archives."""
import gzip
import json
import random
from pathlib import Path
import sys

from panel import KEYS, archived, slide


def audit(folder):
    starts = {s["name"]:s for s in archived() + json.loads((folder/"fresh-starts.json").read_bytes())}
    per_role = {}
    for role in ("previous","trial"):
        report = json.loads((folder/(role+".json")).read_bytes())
        records = {}
        with gzip.open(folder/(role+"-moves.jsonl.gz"), "rt") as turns:
            for line in turns:
                row = json.loads(line)
                result = row["result"]
                identity = (result["start"], result["seed"])
                assert identity not in records
                board = starts[identity[0]]["board"]
                generator = random.Random(result["seed"])
                money = 0
                for turn in row["moves"]:
                    assert turn["board"] == board and turn["key"] in KEYS
                    moved, points = slide(board,turn["key"])
                    assert moved != board and points == turn["gain"]
                    location,value = turn["spawn"]
                    empty = [i for i, tile in enumerate(moved) if tile == 0]
                    drawn = 2 if generator.random() < 0.9 else 4
                    assert (empty[generator.randrange(len(empty))], drawn) == (location, value)
                    assert 0 <= location < 16 and moved[location]==0 and value in (2,4)
                    moved[location]=value
                    assert sum(moved)==sum(board)+value
                    board=moved
                    money+=points
                win = max(board)>=2048
                alive = win or any(slide(board,key)[0]!=board for key in KEYS)
                assert row["final"]==board and (result["moves"],result["gain"])==(len(row["moves"]),money)
                assert (result["win"],result["survived"],result["maximum"])==(win,alive,max(board))
                assert len(row["moves"])<=64 and (len(row["moves"])==64 or win or not alive)
                records[identity]=result
        for name,section in report.items():
            seeds = range(16) if name=="archived" else range(101,105)
            ids = {(k,i) for k in starts for i in seeds if k.startswith("fresh-") == (name=="fresh")}
            rows=section["games"]
            assert len(ids)==section["continuations"]==len(rows)==(96 if name=="archived" else 32)
            assert sorted((r["start"],r["seed"]) for r in rows)==sorted(ids)
            assert all(records[(r["start"],r["seed"])]==r for r in rows)
            assert section["points"]==sum(r["gain"] for r in rows)
            assert section["survived"]==sum(r["survived"] for r in rows)
            assert section["wins"]==sum(r["win"] for r in rows)
        per_role[role]=report
    comparisons={}
    for name in ("archived","fresh"):
        a,b=[per_role[role][name] for role in ("previous","trial")]
        pairs=list(zip(a["games"],b["games"],strict=True))
        assert all((l["start"],l["seed"])==(r["start"],r["seed"]) for l,r in pairs)
        comparisons[name]=dict(before={k:v for k,v in a.items() if k!="games"},
                               after={k:v for k,v in b.items() if k!="games"},
                               gained_survival=sum(not l["survived"] and r["survived"] for l,r in pairs),
                               lost_survival=sum(l["survived"] and not r["survived"] for l,r in pairs),
                               gained_wins=sum(not l["win"] and r["win"] for l,r in pairs),
                               lost_wins=sum(l["win"] and not r["win"] for l,r in pairs))
    return comparisons

if __name__=="__main__":
    print(json.dumps(audit(Path(sys.argv[1])),indent=2))
